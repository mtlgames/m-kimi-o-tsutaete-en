"""This game's script rules for batches.py: Japanese joined into sentences, copies, speaker labels, story order."""
import re

import layout

# Speaker labels drawn inside the text, `神谷「..` -> `Kamiya: ..`
LABELS = {
    "神谷": "Kamiya", "武蔵野": "Musashino", "羽田": "Haneda", "赤坂": "Akasaka", "巣鴨": "Sugamo",
    "吉祥寺": "Kichijoji", "綾瀬": "Ayase", "辰巳": "Tatsumi", "神保": "Jinbo", "両国": "Ryogoku",
    "川崎": "Kawasaki", "幕張": "Makuhari", "神楽坂": "Kagurazaka", "新橋": "Shinbashi", "九段": "Kudan",
    "国立": "Kunitachi", "赤坂の父": "Akasaka's Father", "場内放送": "PA System", "アナウンス": "Announcement",
    "友人": "Friend", "部員": "Club Member", "司会": "Emcee", "観客１": "Spectator 1", "観客２": "Spectator 2",
    "主婦": "Housewife", "中年": "Middle-Aged Man", "中年女": "Middle-Aged Woman", "学生Ａ": "Student A",
    "学生Ｂ": "Student B", "学生Ｃ": "Student C", "学生Ｄ": "Student D", "？？？": "???", "{x00}": "{x00}",
}
CALLED = {"君": "-kun", "さん": "-san", "先輩": "-senpai", "センパイ": "-senpai", "ちゃん": "-chan", "様": "-sama"}
JP_DOTS = re.compile(r"　*・\{n\}　*・\{n\}　*・　*")
JP_LABEL = re.compile("(" + "|".join(sorted(map(re.escape, LABELS), key=len, reverse=True)) + ")　*([「（])")
EN_LABEL = re.compile("(" + "|".join(sorted(map(re.escape, set(LABELS.values())), key=len, reverse=True)) + "): ")
PAPER = {"diary", "response"}


def clean(jp, box):
    """The Japanese without its hand-made wraps and hanging indents. {n} stays only where a paragraph starts."""
    jp = JP_DOTS.sub(layout.DOTS, jp).replace("{K}", "{k}")
    if box == "dialogue":
        jp = jp.replace("{k}{n}{x00}　", "{k}{n}{x00}（")  # m2_0386 page 2 lost its opening bracket
    keep = "\0" if box in PAPER else ""
    parts = jp.split(layout.DOTS)
    parts = [re.sub(r"(?<!\{k\})\{n\}(　*)", lambda m: keep if m[1] else "", p) for p in parts]
    out = layout.DOTS.join(parts).replace("\0", "{n}")
    return re.sub(r"(^|\{n\})　+", r"\1", out)


def pages(text):
    return re.split(r"\{k\}\{n\}", re.sub(r"\{k\}$", "", text))


def labels(text, pattern, names=None):
    out = []
    for page in pages(text):
        m = pattern.match(page)
        name = (names[m[1]] if names else m[1]) if m else ""
        if not out or out[-1] != name:
            out.append(name)
    return out


def problems(entry, en):
    """Everything the shared checks don't know: box fit, labels, thoughts, quoted choices, the player's name."""
    box, out = entry.get("box"), []
    jp = clean(entry["jp"], box)
    out += layout.problems(en, box)
    if "{K}" in en or re.search(r"\{k\}(?!\{n\}|$)", en):
        out.append("write a page break as {k}{n}")
    if entry["jp"].endswith("{k}") != en.endswith("{k}"):
        out.append("final {k} differs from the JP")
    if box == "dialogue":
        want, have = labels(jp, JP_LABEL, LABELS), labels(en, EN_LABEL)
        if want != have:
            out.append(f"speaker labels {have}, JP {want}")
        for page in pages(en):
            m = EN_LABEL.match(page)
            if m and m[1] == "{x00}" and "{x00}（" in jp and "{x00}「" not in jp:
                body = page[m.end():]
                if not (body.startswith("(") and body.endswith(")")):
                    out.append(f"thought page needs (..): {page[:40]!r}")
    if box in ("choice2", "choice4") and jp.startswith("「") and not re.fullmatch(r'".*"', en):
        out.append('choice needs "double quotes" like the JP')
    if jp.count(layout.DOTS) != en.count(layout.DOTS):
        out.append(f"the time-passes page {layout.DOTS} is copied as it is")
    jp_body = "".join(JP_LABEL.sub("", p, count=1) if JP_LABEL.match(p) else p for p in pages(jp))
    en_body = " ".join(EN_LABEL.sub("", p, count=1) if EN_LABEL.match(p) else p for p in pages(en))
    if ("{x00}" in jp_body) != ("{x00}" in en_body):
        out.append("the player's name {x00} is " + ("missing" if "{x00}" in jp_body else "not in the JP"))
    for form, suffix in CALLED.items():
        if "{x00}" + form in jp_body and "{x00}" + suffix not in en_body:
            out.append(f"{{x00}}{form} needs {{x00}}{suffix}")
    if re.search(r"\b(an?) \{x00\}", en_body):
        out.append("a/an before the player's name")
    return out


def twins(docs):
    """{key: the key it copies}: the shared first 230 slots, and the same line repeated in one bank and box."""
    out = {}
    for name, entries in docs:
        first = {}
        for e in entries:
            if e["status"] == "data" or not name.startswith("MESS"):
                continue
            if e.get("dup"):
                out[e["id"]] = e["dup"]
                continue
            base = first.setdefault((e["box"], clean(e["jp"], e["box"])), e["id"])
            if base != e["id"]:
                out[e["id"]] = base
    return {k: out.get(v, v) for k, v in out.items()}


def told(rows, every, options):
    """A chapter as the player meets it: its entries, and heading strings between them. Each option of a choice comes
    with the lines only it leads to (options: branches.read()); a line that several options lead to is repeated under
    each. Repeated lines are never left out: the same words can answer something else here."""
    out, done, last = [], set(), None
    for e in rows:
        key, box = e["id"], e.get("box")
        if e["status"] == "data":
            if label := re.search(r"/\*(.+?)\*/", e["jp"]):
                out.append(f"event {label[1]}")
            last = None
            continue
        if key in done:
            continue
        if key in options:
            group = [k for k, (first, _) in options.items() if first == options[key][0]]
            for n, option in enumerate(group, 1):
                reply = every[option]["box"] == "reply"
                out.append(f"{'reply' if reply else 'option'} {n} of {len(group)}" + (
                    " and her response" if reply else ", then what only it leads to" if options[option][1] else ""))
                out.append(every[option])
                done.add(option)
                for node in options[option][1]:
                    if len(node) > 1:
                        out.append(f"option {n}: the player sees one of these {len(node)} versions")
                    out += [every[k] for k in node]
                    if len(node) > 1:
                        out.append(f"option {n}, end of the versions")
                    done.update(node)
            last = "choice"
            continue
        if last == "choice":
            out.append("whichever option was picked")
        if box == "diary" and last != "diary":
            out.append("diary entry: the player sees one of these versions")
        out.append(e)
        last = box
    return out


def ranges(spec):
    """`m1:230-245,907-918 exe` -> ids in that order; "exe" alone is the whole executable bank."""
    for part in spec.split():
        bank, _, spans = part.partition(":")
        if bank == "exe":
            yield "exe"
            continue
        for span in spans.split(","):
            a, _, b = span.partition("-")
            yield from (f"{bank}_{i:04d}" for i in range(int(a), int(b or a) + 1))
