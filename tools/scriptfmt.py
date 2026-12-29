"""This game's script rules for batches.py: Japanese joined into sentences, copies, speaker labels, story order."""
import re
from collections import Counter

import layout
from branches import MEASURES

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
    out += layout.row_problems(entry, en)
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


def told(rows, every, events):
    """A chapter as the player meets it: its entries, and heading strings between them. Each event (branches.read())
    stands whole at the first line that is its own, so a line several events or options use is written again in each:
    the same words can answer something else there. A slot the game never picks shows its line only if no event picks
    that line anywhere. Lines no event has stay where the bank has them."""
    at, has = {}, Counter()
    picked = {m for event in events for r in event for slots in r.options.values() for m, why in picks(r, slots) if why}
    events = [[r._replace(options={n: tuple(every[m].get("dup") or m if m and (why or m not in picked) else ""
                                            for m, why in picks(r, slots)) for n, slots in r.options.items()})
               for r in event] for event in events]
    whole = {}  # the same event in several routes, or the start of a longer one, is told once
    for event in sorted(events, key=len, reverse=True):
        if every[next(iter(event[0].options.values()))[0]]["box"] == "reply":
            continue  # each route has its first replies once more, without the diary day around them
        same = [repr((r.kind, r.measure, r.options)) for r in event]
        if tuple(same) not in whole:
            whole |= {tuple(same[:n]): None for n in range(1, len(same))}
            whole[tuple(same)] = event
    events = sorted((e for e in whole.values() if e), key=lambda e: (e[0].event[:2], e[0].offset))
    lines = [sorted({m for r in event for slots in r.options.values() for m in slots if m}) for event in events]
    for ids in lines:
        has.update(ids)
    for event, ids in zip(events, lines):
        at.setdefault(next((m for m in ids if has[m] == 1), ids[0]), []).append(event)
    out, loose = [], False
    for e in rows:
        if e["status"] == "data":
            if label := re.search(r"/\*(.+?)\*/", e["jp"]):
                out.append(f"the bank's label: {label[1]}")
        elif e["id"] in has:
            for event in at.get(e["id"], []):
                out += scene(event, every)
                loose = False
        else:
            if not loose and e["id"][0] == "m":
                out.append("lines no event uses, in the order of the bank")
            out.append(e)
            loose = True
    return out


def scene(event, every):
    """One event record by record. What every option of a choice leads to alike, once the options have met again, stands
    after them; everything before that stands under each option."""
    out, at = [f"event {event[0].event}"], 0
    while at < len(event):
        record = event[at]
        at += 1
        if record.kind != "choice":
            out += versions(record, 0, every)
            continue
        end = next((i for i in range(at, len(event)) if event[i].kind == "choice"), len(event))
        met = end
        while met > at and len(set(event[met - 1].options.values())) == 1:
            met -= 1
        for n, (option, (key,)) in enumerate(record.options.items(), 1):
            only = [x for r in event[at:met] for x in versions(r, option, every)]
            reply = every[key]["box"] == "reply"
            out += [f"{'reply' if reply else 'option'} {n} of {len(record.options)}" + (
                " and her response" if reply else ", then what it leads to" if only else ""), every[key], *only]
        if met < len(event):
            out.append("whichever option was picked")
        first = next(iter(record.options))
        out += [x for r in event[met:end] for x in versions(r, first, every)]
        at = end
    return out


def picks(record, slots):
    """[(message, what makes the game pick it, None for never)] of one option of a record."""
    when = MEASURES[record.measure] if record.kind == "line" else ("always",)
    return [(m, when[n] if n < len(when) else None) for n, m in enumerate(slots)]


def versions(record, option, every):
    """The entry of a line record after that option; with several, each under what makes the player see it."""
    by = {}
    for key, why in picks(record, record.options[option]):
        if why or key:
            by.setdefault(key, []).append(why)
    if len(by) == 1:
        return [every[key] for key in by if key]
    out, levels = ["one of these, never two"], sum(map(bool, MEASURES[record.measure]))
    for key, reasons in sorted(by.items(), key=lambda item: not any(item[1])):  # what the game never picks comes last
        reasons = [why for why in reasons if why]
        said = " or ".join([*reasons[:1], *(why.removeprefix(why.split()[0] + " ") for why in reasons[1:])])
        out.append(("always" if len(reasons) == levels else said or "in the data, but the game never picks it")
                   + ("" if key else ": nothing is shown"))
        if key:
            out.append(every[key])
    return [*out, "end of these"]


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
