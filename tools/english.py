"""Insert the translated script into an unpacked disc tree: engine patches, proportional font, EXE and message text.

Rows without English keep their Japanese, so a pilot or a half-finished script still builds.
"""
import json
import string
import struct
import subprocess

import bdp
import build
import gfx
import layout
import marker

VWF = build.ROOT / "tools/vwf.asm"
NAME = build.ROOT / "tools/name.asm"  # after vwf.asm: it reads the advance table
BASE = 0x8000F800


def encode_message(text, box):
    """{n} {k} {x00} -> /n /k /x00. A literal slash travels as DEL, which english.asm turns back into '/'."""
    out = (layout.render(text, box).replace("/", "\x7f").replace("{n}", "/n").replace("{k}", "/k")
           .replace("{x00}", "/x00").replace("{tab}", "\t"))
    if "{" in out:
        raise ValueError(f"unknown code in {text!r}")
    raw = out.encode("ascii")
    if len(raw) + out.count("/x00") * 4 >= 2048:
        raise ValueError(f"message over 2 KB: {text[:60]!r}")
    return raw


def full_width(text):
    """The memory card manager of the console shows a save's title in full-width Shift-JIS only."""
    out = "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in text)
    if len(out) > 32:
        raise ValueError(f"save title over 32 characters: {text!r}")
    return out


KEY_TABLE = 0x8006D128  # [page][block][row][column] pointers, 2 x 3 x 8 x 5
DIGITS = "０１２３４５６７８９"


def keyboard(exe, cursor):
    """The name and birthday keys. Letters are one byte, with a 3 px space that centres them in the cell. Digits
    stay the two-byte strings the birthday check compares; names refuse them. The arrow moves to the given name."""
    def pointer(address):
        return struct.unpack_from("<I", exe, address - BASE)[0]

    def text(address):
        start = address - BASE
        return exe[start:exe.index(0, start)].decode("cp932")

    original = [pointer(KEY_TABLE + 4 * i) for i in range(240)]
    keys = {text(p): p for p in original}
    for label in [" " + c for c in string.ascii_letters + "-'.!?&"] + ["→"]:
        raw = label.encode("cp932") + b"\0"
        exe[cursor - BASE:cursor - BASE + len(raw)] = raw
        keys[label] = cursor
        cursor += (len(raw) + 3) & ~3

    def block(letters):
        return [[" " + c for c in letters[i:i + 5]] for i in range(0, 26, 5)] + [["→"], []]

    digits = [list(DIGITS[:5]), list(DIGITS[5:])]
    symbols = [[" " + c for c in "-'.!?"], [" &"]] + [[]] * 4 + digits
    pages = [[block(string.ascii_uppercase), block(string.ascii_lowercase), symbols],
             [[[]] * 8, [[]] * 8, [[]] * 6 + digits]]
    cells = [keys[label] for page in pages for part in page for row in part for label in (row + ["　"] * 5)[:5]]
    struct.pack_into("<240I", exe, KEY_TABLE - BASE, *cells)
    return cursor


def patch_tree(tree, script=build.ROOT / "script"):
    path = tree / "SLPS_003.93"
    for asm in (marker.ASM, VWF, NAME):
        subprocess.run([marker.ARMIPS, asm, "-erroronwarning"], cwd=tree, check=True)
    exe = bytearray(path.read_bytes())
    layout.justify(exe, BASE)
    cursor, done = marker.POOL, 0
    for r in json.loads((script / "exe.json").read_text(encoding="utf-8")):
        if r["en"]:
            text = full_width(r["en"]) if r["box"] == "card_title" else r["en"].replace("/", "\x7f")
            cursor = marker.relocate(exe, r, text.encode("cp932"), cursor)
            done += 1
    cursor = keyboard(exe, cursor)
    if cursor > marker.LIMIT:
        raise ValueError(f"relocated strings pass {marker.LIMIT:#x}")
    path.write_bytes(exe)
    print(f"EXE: {done} strings, relocated {cursor - marker.POOL} bytes")
    gfx.patch_tree(tree)
    for route in range(1, 5):
        bank = f"MESS0{route}"
        path = tree / "EVENT" / f"{bank}.BDP"
        payload, = bdp.unpack(path.read_bytes())
        lines = payload.split(b"\r\n")
        rows = json.loads((script / f"{bank}.json").read_text(encoding="utf-8"))
        for r in rows:
            if r["en"]:
                lines[2 + r["slot"]] = encode_message(r["en"], r["box"])
        path.write_bytes(bdp.pack([b"\r\n".join(lines)]))
        print(f"{bank}: {sum(bool(r['en']) for r in rows)}/{len(rows)} translated")
