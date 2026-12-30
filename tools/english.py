"""Insert the translated script into an unpacked disc tree: engine patches, proportional font, EXE and message text.

Rows without English keep their Japanese, so a pilot or a half-finished script still builds.
"""
import json
import re
import string
import struct
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import bdp
import build
import extract
import gfx
import layout
import marker

VWF = build.ROOT / "tools/vwf.asm"
NAME = build.ROOT / "tools/name.asm"  # after vwf.asm: it reads the advance table
BASE = 0x8000F800


def encode_message(text, box):
    """{n} {k} {x00} -> /n /k /x00. A literal slash travels as DEL, which english.asm turns back into '/'.
    {tab} is left out with its spaces: the font has no tab, and the original shows a stray "?" there."""
    text = re.sub(r"\{tab\} *", "", text)
    out = (layout.render(text, box).replace("/", "\x7f").replace("{n}", "/n").replace("{k}", "/k")
           .replace("{x00}", "/x00"))
    if "{" in out:
        raise ValueError(f"unknown code in {text!r}")
    if not out.replace("\u30fb", "").isascii():  # the stacked dots of layout.wrap are the only two-byte text
        raise ValueError(f"not a letter of the English font in {text!r}")
    raw = out.encode("cp932")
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

    def block(letters, extra=()):
        rows = [[" " + c for c in letters[i:i + 5]] for i in range(0, 26, 5)]
        rows[-1].extend(extra)
        return rows + [["→"], []]

    digits = [list(DIGITS[:5]), list(DIGITS[5:])]
    symbols = [[" " + c for c in "-'.!?"], [" &"]] + [[]] * 4 + digits
    pages = [[block(string.ascii_uppercase, ["AB"]), block(string.ascii_lowercase), symbols],
             [[[]] * 8, [[]] * 8, [[]] * 6 + digits]]
    cells = [keys[label] for page in pages for part in page for row in part for label in (row + ["　"] * 5)[:5]]
    exe[KEY_TABLE - BASE:KEY_TABLE - BASE + 960] = struct.pack("<240I", *cells)
    return cursor


ASM = (marker.ASM, VWF, NAME)
# english.asm is shared with the marker build; this leaves out the sizes vwf.asm sets for proportional text.
FLAGS = ("-definelabel", "PROPORTIONAL", "1")


def listed_blocks(listing):
    """[(start, end)] offsets of what armips emitted, from its -temp listing: one block per unbroken run of
    statements, so a file that writes a byte twice gives two blocks that overlap."""
    lines = re.findall(r"^([0-9A-F]{8}) +(\S+)", listing, re.M)
    out, open_block = [], False
    for (address, word), (following, _) in zip(lines, lines[1:]):
        start, end = int(address, 16), int(following, 16)
        if word == ".org" or address == "FFFFFFFF" or end <= start:
            open_block = open_block and word != ".org"
            continue
        if open_block and out[-1][1] == start - BASE:
            out[-1][1] = end - BASE
        else:
            out.append([start - BASE, end - BASE])
        open_block = True
    return out


def assemble(folder, asm):
    """Run armips on the EXE in folder; returns the blocks it wrote, in order."""
    with TemporaryDirectory() as tmp:
        listing = Path(tmp) / "listing.txt"
        subprocess.run([marker.ARMIPS, asm, *FLAGS, "-erroronwarning", "-temp", listing], cwd=folder, check=True)
        return listed_blocks(listing.read_text(encoding="utf-8-sig"))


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


class Exe(bytearray):
    """The EXE being patched. Every byte or slice assignment is logged, as it is, before it is applied: a second
    write to a byte stays visible in the log. Writing any other way (pack_into) leaves no entry and fails the check."""

    def __init__(self, data, writes=None):
        super().__init__(data)
        self.writes, self.writer = writes, ""

    def __setitem__(self, key, value):
        if isinstance(key, slice):
            start, stop, _ = key.indices(len(self))
            new = bytes(value)
            if len(new) != stop - start:
                raise ValueError(f"{self.writer}: a write at {start:#x} would resize the EXE")
        else:
            start = range(len(self))[key]
            stop, new = start + 1, bytes([value])
        if self.writes is not None:
            self.writes.append((start, bytes(self[start:stop]), new, self.writer))
        super().__setitem__(key, value)


def patch_exe(tree, script=build.ROOT / "script", writes=None):
    """Patch the EXE in tree. With a list in writes, record each write in order as (offset, before, after, writer)."""
    path = tree / "SLPS_003.93"
    for asm in ASM:
        before = path.read_bytes()
        blocks = assemble(tree, asm)
        if writes is not None:
            after = path.read_bytes()
            writes.extend((a, before[a:b], after[a:b], asm.name) for a, b in blocks)
    exe = Exe(path.read_bytes(), writes)
    exe.writer = "layout.justify"
    layout.justify(exe, BASE)
    cursor, done = marker.POOL, 0
    for r in json.loads((script / "exe.json").read_text(encoding="utf-8")):
        if r["en"]:
            exe.writer = r["id"]
            cursor = marker.relocate(exe, r, exe_bytes(r), cursor)
            done += 1
    exe.writer = "keyboard"
    cursor = keyboard(exe, cursor)
    if cursor > marker.LIMIT:
        raise ValueError(f"relocated strings pass {marker.LIMIT:#x}")
    path.write_bytes(exe)
    print(f"EXE: {done} strings, relocated {cursor - marker.POOL} bytes")


SHARED = 230  # the first slots hold the same text in all four banks


def write_lists(tree, folder, script=build.ROOT / "script"):
    """strings.tsv (id, hex number, the one tools/debug/tour.lua logs when the game reads the string: bank and slot
    of a message, address of an EXE string) and text.tsv (id, group, jp, en) of a built tree, for the QA gates."""
    exe = (tree / "SLPS_003.93").read_bytes()
    literals = {pc: address for address, pc in extract.literal_refs(exe)}
    strings, text = [], ["id\tgroup\tjp\ten"]
    for path in sorted(script.glob("*.json")):
        for r in json.loads(path.read_text(encoding="utf-8")):
            if not r["en"]:
                continue
            if path.stem == "exe":
                at = literals[int(r["lui"][0], 16)] if r["lui"] else struct.unpack_from(
                    "<I", exe, int(r["ptr"][0], 16) - BASE)[0]
            else:
                at = 0x10000 * (1 if r["slot"] < SHARED else int(path.stem[-1])) + r["slot"]
            strings.append(f"{r['id']}\t{at:X}")
            text.append("\t".join([r["id"], r["box"], r["jp"], r["en"]]))
    for name, lines in (("strings.tsv", strings), ("text.tsv", text)):
        (folder / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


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
