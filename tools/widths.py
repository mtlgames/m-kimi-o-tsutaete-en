"""Export renderer-facing strings for boxes.py and enforce line/page limits."""
import json
import re
import unicodedata

import layout
from build import ROOT
from marker import INTERNAL, QA

BOXES = ROOT / "docs/boxes.tsv"
TEXT = QA / "text.tsv"
# The original print routine never wraps these long lines. Keep the JP
# overhangs visible in the width report, and require the English to fit.
JP_OVER = {"m2_0363", "m2_0702", "m3_0248", "m4_0247", "m4_0685",
           "m2_1236", "m4_1113", "e800106B4", "e80012790", "e80011EB8"}


def cells(line):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in line)


def field(row, group):
    if group == "prompt":
        if row["id"] == "e80012D5C":
            return "blood_prompt"
        if row["id"] in ("e80012D34", "e80012D78"):
            return "birthday_prompt"
        return "name_prompt"
    return group


def rendered(s, group):
    if group.endswith("_prompt"):
        s = s.split("__")[0].rstrip()
    if group == "date":
        s = s.replace("%2d", "12").replace("%s", "WW")
    if group == "error":
        s = s.replace("%d", "9999")
    return (s.replace("{x00}", "WWWWWWWW").replace("{tab}", "")
            .replace("{K}", "{k}").replace("{k}{n}", "\f").removesuffix("{k}")
            .replace("{n}", "\n"))


def check_fit(key, group, text, limit):
    pages = text.split("\f")
    if len(pages) > 1 and group != "dialogue":
        raise ValueError(f"{key} page wait in {group}")
    for page in pages:
        lines = page.split("\n")
        budget = {"dialogue": 3, "diary": 12, "response": 4}.get(group, 1)
        if len(lines) > budget:
            raise ValueError(f"{key} exceeds {budget} rows")
        for i, line in enumerate(lines):
            maximum = limit
            if group == "dialogue" and i == 2:
                maximum = 39
            if group == "diary" and i in (6, 7):
                maximum = 17  # avatar hair at x138
            if cells(line) > maximum:
                raise ValueError(f"{key} exceeds {maximum} cells: {line!r}")


def export_english(folder):
    """(text TSV, boxes TSV) in folder for boxes.py: every shipped English string under the box it is drawn in, as
    drawn. The widths are proportional pixels, so layout's limits own them (wrap "px") and boxes.py checks that each
    group has a measured box and shot. ValueError on a string that does not fit or a group with no box."""
    out, bad = [], []
    for path in sorted((ROOT / "script").glob("*.json")):
        for row in json.loads(path.read_text(encoding="utf8")):
            if not row["en"]:
                continue
            group = layout.field(row)
            bad += [f"{row['id']} ({group}): {p}" for p in layout.row_problems(row, row["en"])]
            if group == "card_title":  # the console's card manager draws it, not a game box
                continue
            en = row["en"]
            if group in layout.BOXES and group not in layout.INPUTS:
                en = "\n".join(line for page in layout.wrap(layout.expand(row, en), group) for line in page)
            en = en.replace("{x00}", "M" * layout.NAME_MAX).replace("{k}", "").replace("{tab}", "")
            jp = rendered(row["jp"], group)
            if group == "reply":  # diary replies are picked in the four-way choice box
                group = "choice4"
            out.append("\t".join([row["id"], group,*(s.replace("\f", "\n").replace("\n", r"\n") for s in (jp, en))]))
    if bad:
        raise ValueError(f"{len(bad)} strings do not fit: " + "; ".join(bad[:8]))
    text, boxes = folder / "en_text.tsv", folder / "en_boxes.tsv"
    text.write_text("\n".join(out) + "\n", encoding="utf8", newline="\n")
    measured = [line.split("\t") for line in BOXES.read_text(encoding="utf8").splitlines() if not line.startswith("#")]
    boxes.write_text("".join("\t".join([g, "px", limit, shot, note]) + "\n" for g, _, limit, shot, note in measured),
                     encoding="utf8", newline="\n")
    return text, boxes


def export():
    limits = {}
    for line in BOXES.read_text(encoding="utf8").splitlines():
        if line.startswith("#"):
            continue
        group, mode, limit, shot, note = line.split("\t")
        limits[group] = int(limit) // (6 if mode == "px" else 1)
    rows = {r["id"]: r for path in (ROOT / "script").glob("*.json")
            for r in json.loads(path.read_text(encoding="utf8"))
            if r["status"] != "data" and r["box"] not in INTERNAL}
    seen, over = set(), set()
    with TEXT.open("w", encoding="utf8") as out:
        for line in (QA / "markers.tsv").read_text(encoding="utf8").splitlines():
            key, box, marker = line.split("\t")
            row = rows.pop(key)
            if box == "card_title":
                if len(marker.encode("cp932")) != 62 or not marker.startswith("［Ｍ５］"):
                    raise ValueError("Invalid BIOS title")
                continue
            group = field(row, box)
            seen.add(group)
            if key.startswith("m"):
                if not marker.startswith(f"[{key}]"):
                    raise ValueError(key)
                marker = (marker.replace("/x00", "{x00}").replace("/k", "{k}")
                          .replace("/n", "{n}").replace("\x7f", "/"))
            jp = rendered(row["jp"], group)
            en = rendered(marker, group)
            limit = limits[group]
            if max(map(cells, jp.splitlines())) > limit:
                over.add(key)
            check_fit(key, group, en, limit)
            values = [s.replace("\f", "\n").replace("\n", r"\n") for s in (jp, en)]
            print(key, group, *values, sep="\t", file=out)
    if rows or seen != limits.keys() or over != JP_OVER:
        raise ValueError(f"missing {list(rows)[:6]}, groups {seen ^ limits.keys()}, JP overhang {over ^ JP_OVER}")
    print(f"{len(seen)} measured groups. Original JP overhangs: {', '.join(sorted(over))}")
