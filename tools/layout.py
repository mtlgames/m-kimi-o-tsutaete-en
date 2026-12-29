"""Proportional English layout: letter widths, word wrap and box limits. Used by the build, batches.py and the tests.

    python -X utf8 tools/layout.py "Kamiya: Some text{k}{n}Second page" [box]   show the wrapped lines and widths

The game's own 6x11 letters keep their shapes. tools/vwf.asm changes the pen advance; justify() moves each
bitmap to the left edge of its cell and returns the advance table, which must equal advance() below.
Script text holds paragraphs: {k}{n} starts a new page, {n} forces a line break, everything else wraps here.
"""
import re
import string
import sys
from itertools import combinations

FONT = 0x8006DE24  # 11 bytes per glyph, '!' first
ADVANCE = 0x80093200
CELL = 6
# Pen advance by letter; everything not listed (capitals, digits, symbols) stays at the 6 px cell.
NARROW = {2: ".il|", 3: " '!,:;[]`Ij", 4: "()-ft^{}", 5: "abcdeghknopqrsuvxyz<>", 7: "#%&@MW"}
WIDTHS = {c: w for w, chars in NARROW.items() for c in chars}
SURNAME = 56  # {x00}: the name entry takes eight letters, the widest are 7 px (M, W)
TOKEN = re.compile(r"\{[^}]*\}")
DOTS = ".{n}.{n}."
# box: (line widths in px, the last one repeats; lines per page; pages allowed)
# The avatar covers the end of page lines 7 and 8. Her answer to the last reply, none or up to 4 lines, is printed above
# the entry (8001FF60), so any of the entry's lines 3 to 8 can land there.
DIARY = [112] * 2 + [102] * 6 + [112] * 4
BOXES = {
    "dialogue": ([236, 236, 230], 3, True),  # the page arrow sits at the end of line 3
    "choice2": ([236], 1, False), "choice4": ([236], 1, False), "reply": ([236], 1, False),
    "diary": (DIARY, 12, False),
    "response": ([102], 4, False),  # tops the next page of the diary, above that day's entry
    "schedule": ([150], 1, False), "weekday": ([18], 1, False), "diary_weekday": ([18], 1, False),
    "location": ([92], 1, False), "job": ([92], 1, False), "job_label": ([42], 1, False),
    "weekend": ([92], 1, False), "gift": ([92], 1, False), "price": ([42], 1, False),
    "card": ([132], 1, False), "empty_slot": ([48], 1, False), "credits": ([264], 1, False),
    "error": ([236], 1, False), "date": ([90], 1, False),
    "name_prompt": ([108], 1, False), "birthday_prompt": ([108], 1, False), "blood_prompt": ([108], 1, False),
}


NAME_MAX = 8  # letters per name field, tools/name.asm
NAME_LETTERS = set(string.ascii_letters + "-'.!?&")  # what the keyboard types
TITLE_MAX = 31  # full-width characters: the card manager's title field holds 63 bytes and the end byte
SLOT_BYTES = 9  # the empty-slot strings are copied as ten bytes each, end byte included
EMPTY_SLOT = ("e8001288C", "e80012898")
PROMPTS = {"e80012D08": "name_prompt", "e80012DA0": "name_prompt", "e80012D34": "birthday_prompt",
           "e80012D78": "birthday_prompt", "e80012D5C": "blood_prompt"}
# The input fields drawn as underscores after a prompt, as (x in the string, width). The typed text goes there at a
# fixed place, so a prompt may be worded freely only up to the first field. 2 px of play.
INPUTS = {"name_prompt": [(114, 66), (192, 66)], "birthday_prompt": [(113, 12), (131, 12), (167, 12), (185, 12)],
          "blood_prompt": [(114, 12)]}
# Widest value of each printf conversion, by row: message ids are signed halfwords; date is month, day, weekday.
ARGUMENTS = {"e80011EB8": ("32767", "32767"), "e80012CB8": ("12", "31", "Wed")}
CONVERSION = re.compile(r"%[-+ 0#]*\d*[ds]")


def field(row):
    """The measured box a script row is drawn in. The extractor's box name is not one for every row."""
    key, box = row.get("id"), row.get("box")
    if key in EMPTY_SLOT:
        return "empty_slot"
    if box == "prompt":
        return PROMPTS.get(key, box)
    if box == "weekday" and row.get("ptr", [""])[0].startswith("8006D"):
        return "diary_weekday"
    return box


def expand(row, text):
    """The text with its printf arguments at their widest; ValueError when a conversion has none. The English must
    keep the Japanese conversions, flags and widths included: the game pads to the width before drawing."""
    want = CONVERSION.findall(row.get("jp", ""))
    if want and (CONVERSION.findall(text) != want or "%" in CONVERSION.sub("", text)):
        raise ValueError(f"printf conversions must be exactly {' '.join(want)}: {text!r}")
    values = iter(ARGUMENTS.get(row.get("id"), ()))
    try:
        out = CONVERSION.sub(lambda _: next(values), text)
    except (StopIteration, RuntimeError):
        raise ValueError(f"a printf conversion without a known widest value: {text!r}") from None
    if next(values, None) is not None:
        raise ValueError(f"a printf conversion is missing: {text!r}")
    return out


def row_problems(row, en):
    """What doesn't fit the field this row is drawn in: pixels as expanded, byte limits, input templates."""
    box = field(row)
    if box == "card_title":  # drawn by the console's card manager, not the game
        return [f"save title is {len(en)} characters, limit {TITLE_MAX}"] if len(en) > TITLE_MAX else []
    if box == "default_name":
        if len(en) > NAME_MAX or set(en) - NAME_LETTERS:
            return [f"a default name is up to {NAME_MAX} keyboard letters: {en!r}"]
        return []
    try:
        shown = expand(row, en)
    except ValueError as e:
        return [str(e)]
    if box in INPUTS:
        first = shown.find("_")
        fields = [(px(shown[:m.start()]), px(m[0])) for m in re.finditer("_+", shown)]
        if (len(fields) != len(INPUTS[box]) or set(shown[first:]) - set("_ /")
                or any(abs(x - a) > 2 or w != b for (x, w), (a, b) in zip(fields, INPUTS[box]))):
            return [f"{box} input fields are {fields} (x, width), the screen has {INPUTS[box]}"]
        return problems(shown[:first].rstrip(), box)
    out = problems(shown, box)
    if box == "empty_slot" and len(en.encode("cp932")) > SLOT_BYTES:
        out.append(f"empty-slot string is over {SLOT_BYTES} bytes: {en!r}")
    return out


def advance(char):
    return WIDTHS.get(char, CELL if char < "\x7f" else 2 * CELL)


def px(text):
    """Rendered width; codes other than the surname draw nothing."""
    text = text.replace("{x00}", "\0")
    return sum(SURNAME if c == "\0" else advance(c) for c in TOKEN.sub("", text))


def limit(box, line):
    widths = BOXES[box][0]
    return widths[min(line, len(widths) - 1)]


def balance(lines, at, box, indent):
    """The end of a paragraph (page lines at, at + 1, ..) broken anew into as many lines, so that its last line is not
    one word alone. Then the fewest one-word lines, then the breaks nearest to the old ones. Unchanged if none fits."""
    words, best = " ".join(lines).split(), None
    for cuts in combinations(range(1, len(words)), len(lines) - 1):
        ends = (0, *cuts, len(words))
        new = [(indent if n == 0 else "") + " ".join(words[a:b]) for n, (a, b) in enumerate(zip(ends, ends[1:]))]
        if ends[-1] - ends[-2] > 1 and all(px(line) <= limit(box, at + n) for n, line in enumerate(new)):
            key = sum(b - a == 1 for a, b in zip(ends, ends[1:])), -sum(cuts)
            best = min(best or (key, new), (key, new))
    return best[1] if best else lines


def wrap(text, box):
    """[[line, ..], ..] per page. Words never split; a word wider than the line is left for problems() to report."""
    pages = []
    for page in re.split(r"\{[kK]\}\{n\}", re.sub(r"\{k\}$", "", text)):
        lines = []
        if page.endswith(DOTS):  # "time passes": the original's own dots in their old place, 120 px in; "." is too faint
            speaker = page[:-len(DOTS)].rstrip()
            pages.append([start + " " * ((120 - px(start)) // px(" ")) + "\u30fb" for start in (speaker, "", "")])
            continue
        for part in page.split("{n}"):
            first, line = len(lines), ""
            # Diary paragraphs are indented like the original: it also sets her response off from the entry above.
            indent = "   " if box in ("diary", "response") else re.match(" *", part)[0]
            for word in part.split():
                trial = f"{line} {word}" if line else indent + word
                if line and px(trial) > limit(box, len(lines)):
                    lines.append(line)
                    line = word
                else:
                    line = trial
            lines.append(line)
            if len(lines) > first + 1 and " " not in line:
                at = max(first, len(lines) - 4)
                lines[at:] = balance(lines[at:], at, box, indent if at == first else "")
        pages.append(lines)
    return pages


def problems(text, box):
    """What doesn't fit, in words a translator can act on."""
    if box not in BOXES:
        return [f"no measured box {box!r}"]
    _, rows, paged = BOXES[box]
    pages, out = wrap(text, box), []
    if len(pages) > 1 and not paged:
        out.append(f"page break in a {box} box")
    for n, lines in enumerate(pages, 1):
        where = f"page {n}: " if len(pages) > 1 else ""
        if len(lines) > rows:
            out.append(f"{where}{len(lines)} lines, the {box} box holds {rows} (over by: {' '.join(lines[rows:])!r})")
        out += [f"{where}line {i + 1} is {px(line)} px, limit {limit(box, i)}: {line!r}"
                for i, line in enumerate(lines) if px(line) > limit(box, i)]
    return out


def render(text, box):
    """Wrapped text with the game's own codes in token form, ready for the encoder."""
    tail = "{k}" if text.endswith("{k}") else ""
    return "{k}{n}".join("{n}".join(lines) for lines in wrap(text, box)) + tail


def justify(exe, base):
    """Left-justify the letters in the EXE image and write the advance table. Digits and wide symbols stay put."""
    for code in range(0x21, 0x7F):
        c = chr(code)
        start = FONT - base + (code - 0x21) * 11
        rows = bytes(exe[start:start + 11])
        if c == "-":  # five pixels wide in the original: too long inside "Kamiya-san"
            rows = bytes(0xE0 if r else 0 for r in rows)
        elif advance(c) != CELL or c.isalpha():
            ink = 0
            for r in rows:
                ink |= r
            left = 8 - ink.bit_length() - (c in "Ij!:;" and advance(c) > 2 and bin(ink).count("1") == 1)
            rows = bytes((r << left) & 0xFF if left >= 0 else r >> 1 for r in rows)
        if rows != exe[start:start + 11]:  # the asm's own glyphs stay written once: the ledger fails a rewrite
            exe[start:start + 11] = rows
        ink = 0
        for r in rows:
            ink |= r
        right = max((i for i in range(8) if ink & (0x80 >> i)), default=-1) + 1
        if right > advance(c):  # touching is allowed only for box-drawing underscores
            raise ValueError(f"{c!r}: {right} px of ink in a {advance(c)} px advance")
    at = ADVANCE - base
    exe[at:at + 0x80] = bytes(advance(chr(i)) if i >= 0x20 else CELL for i in range(0x80))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    text, box = sys.argv[1], (sys.argv[2:] or ["dialogue"])[0]
    for page in wrap(text, box):
        for i, line in enumerate(page):
            print(f"{px(line):4}/{limit(box, i)}  {line}")
        print("--")
    print("; ".join(problems(text, box)) or "OK")
