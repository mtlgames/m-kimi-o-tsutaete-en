"""Insert the translated script into an unpacked disc tree: engine patches, proportional font, EXE and message text.

Rows without English keep their Japanese, so a pilot or a half-finished script still builds.
"""
import json
import string
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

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
    if len(out) > layout.TITLE_MAX:
        raise ValueError(f"save title over {layout.TITLE_MAX} characters: {text!r}")
    return out


def exe_bytes(row):
    """A translated EXE string as it is stored."""
    text = full_width(row["en"]) if row["box"] == "card_title" else row["en"].replace("/", "\x7f")
    return text.encode("cp932")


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


ASM = (marker.ASM, VWF, NAME)
# english.asm is shared with the marker build; this leaves out the sizes vwf.asm sets for proportional text.
FLAGS = ("-definelabel", "PROPORTIONAL", "1")


def assemble(folder, asm):
    subprocess.run([marker.ARMIPS, asm, *FLAGS, "-erroronwarning"], cwd=folder, check=True)


def asm_written(asm, size):
    """Every offset the file writes, same value as before or not: assemble onto an all-00 and an all-FF image."""
    touched = set()
    for fill in (0, 0xFF):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "SLPS_003.93"
            path.write_bytes(bytes([fill]) * size)
            assemble(tmp, asm)
            touched.update(i for i, b in enumerate(path.read_bytes()) if b != fill)
    return touched


def runs(offsets):
    """[(start, end)] of the contiguous stretches."""
    out = []
    for i in sorted(offsets):
        if out and out[-1][1] == i:
            out[-1][1] = i + 1
        else:
            out.append([i, i + 1])
    return out


def patch_exe(tree, script=build.ROOT / "script", writes=None):
    """Patch the EXE in tree. With a list in writes, record each write in order as (offset, before, after, writer)."""
    path = tree / "SLPS_003.93"
    exe = bytearray(path.read_bytes())
    last = bytes(exe)

    def record(writer, also=()):
        nonlocal last
        if writes is None:
            return
        changed = {i for i in range(len(exe)) if exe[i] != last[i]} if exe != last else set()
        writes.extend((a, last[a:b], bytes(exe[a:b]), writer) for a, b in runs(changed | set(also)))
        last = bytes(exe)

    for asm in ASM:
        assemble(tree, asm)
        exe = bytearray(path.read_bytes())
        record(asm.name, asm_written(asm, len(exe)) if writes is not None else ())
    layout.justify(exe, BASE)
    record("layout.justify")
    cursor, done = marker.POOL, 0
    for r in json.loads((script / "exe.json").read_text(encoding="utf-8")):
        if r["en"]:
            cursor = marker.relocate(exe, r, exe_bytes(r), cursor)
            record(r["id"])
            done += 1
    cursor = keyboard(exe, cursor)
    record("keyboard")
    if cursor > marker.LIMIT:
        raise ValueError(f"relocated strings pass {marker.LIMIT:#x}")
    path.write_bytes(exe)
    print(f"EXE: {done} strings, relocated {cursor - marker.POOL} bytes")


def patch_tree(tree, script=build.ROOT / "script"):
    patch_exe(tree, script)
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
