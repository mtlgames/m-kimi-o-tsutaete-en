"""Proportional English layout: letter widths, word wrap and box limits. Used by the build, batches.py and the tests.

    python -X utf8 tools/layout.py "Kamiya: Some text{k}{n}Second page" [box]   show the wrapped lines and widths

The game's own 6x11 letters keep their shapes. tools/vwf.asm changes the pen advance; justify() moves each
bitmap to the left edge of its cell and returns the advance table, which must equal advance() below.
Script text holds paragraphs: {k}{n} starts a new page, {n} forces a line break, everything else wraps here.
"""
import re
import sys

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
DIARY = [112] * 6 + [102] * 2 + [112] * 4  # the avatar covers the end of lines 7 and 8
BOXES = {
    "dialogue": ([236, 236, 230], 3, True),  # the page arrow sits at the end of line 3
    "choice2": ([236], 1, False), "choice4": ([236], 1, False), "reply": ([236], 1, False),
    "diary": (DIARY, 12, False),
    "response": ([102], 4, False),  # may start beside the avatar when the entry is short
    "schedule": ([150], 1, False), "weekday": ([18], 1, False), "diary_weekday": ([18], 1, False),
    "location": ([92], 1, False), "job": ([92], 1, False), "job_label": ([42], 1, False),
    "weekend": ([92], 1, False), "gift": ([92], 1, False), "price": ([42], 1, False),
    "card": ([132], 1, False), "empty_slot": ([48], 1, False), "credits": ([264], 1, False),
    "error": ([236], 1, False), "date": ([90], 1, False),
    "name_prompt": ([108], 1, False), "birthday_prompt": ([108], 1, False), "blood_prompt": ([108], 1, False),
}


def advance(char):
    return WIDTHS.get(char, CELL if char < "\x7f" else 2 * CELL)


def px(text):
    """Rendered width; codes other than the surname draw nothing."""
    text = text.replace("{x00}", "\0")
    return sum(SURNAME if c == "\0" else advance(c) for c in TOKEN.sub("", text))


def limit(box, line):
    widths = BOXES[box][0]
    return widths[min(line, len(widths) - 1)]


def wrap(text, box):
    """[[line, ..], ..] per page. Words never split; a word wider than the line is left for problems() to report."""
    pages = []
    for page in re.split(r"\{[kK]\}\{n\}", re.sub(r"\{k\}$", "", text)):
        lines = []
        if page == DOTS:
            pages.append([" " * 38 + "."] * 3)  # "time passes", centred like the original
            continue
        for part in page.split("{n}"):
            line = ""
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
        pages.append(lines)
    return pages


def problems(text, box):
    """What doesn't fit, in words a translator can act on."""
    if box not in BOXES:
        return []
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
