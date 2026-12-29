"""Dump SLPS-00393's original text to script/*.json. Never overwrite an existing bank."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory

import bdp
import build
from tbl import Table

SCRIPT = build.ROOT / "script"
BASE = 0x80010000
MAGIC = b"@MES951201"
CRLF = b"\r\n"
DIARY = {1: 895, 2: 859, 3: 877, 4: 855}


def cp932():
    # Generate the Thingy table from the standard codec, independent of the dump.
    for char in range(0x20, 0x7F):
        yield f"{char:02X}={chr(char)}"
    for char in range(0xA1, 0xE0):
        yield f"{char:02X}={bytes([char]).decode('cp932')}"
    for lead in (*range(0x81, 0xA0), *range(0xE0, 0xFD)):
        for trail in range(0x40, 0xFD):
            pair = bytes([lead, trail])
            try:
                glyph = pair.decode("cp932")
            except UnicodeDecodeError:
                continue
            yield f"{pair.hex()}={glyph}"
    yield "09={tab}"
    for code in ("n", "k", "K", "x00", "x01", "H", "V", "v", "Z", "z"):
        yield ("/" + code).encode().hex() + "={" + code + "}"
    yield "2F50={P:2}"


JP = Table(cp932())


def row(key, raw, box, lang, *, limit=None, note="", data=False):
    jp, used = JP.decode(raw, length=len(raw))
    if used != len(raw) or JP.encode(jp) != raw:
        raise ValueError(f"{key}: lossy decoding")
    return {"id": key, "jp": jp, lang: "", "max": limit, "box": box,
            "status": "data" if data else "new", "notes": note}


def messages(payload, route, lang):
    magic, count, *lines, tail = payload.split(CRLF)
    if magic != MAGIC or count != str(len(lines)).encode() or tail:
        raise ValueError(f"MESS0{route}: bad header or record count")
    offset = len(magic) + len(count) + 4
    for index, raw in enumerate(lines):
        key = f"m{route}_{index:04d}"
        if re.search(rb"[\x00\r\n]", raw):
            raise ValueError(f"{key}: invalid record")
        box, note = "dialogue", ""
        if not raw:
            note = "Empty slot"
        elif index == 0:
            note = "Player name macro template"
        elif index == DIARY[route]:
            note = "Diary section header"
        elif re.fullmatch(rb"(?:/n)?/\*[^*/]+\*/(?:/n)?", raw):
            note = "Event label"
        elif index > DIARY[route]:
            # Twelve consecutive slots per diary event, including the label.
            pos = (index - DIARY[route]) % 12
            box = "diary" if pos <= 3 else "reply" if pos <= 7 else "response"
        entry = row(key, raw, box if not note else "data", lang, note=note, data=bool(note))
        entry.update(slot=index, offset=offset)
        if route != 1 and index < 230 and not note:
            entry["dup"] = f"m1_{index:04d}"
        if key == "m1_0627":
            entry["notes"] = "Original {K} is a typo for {k}. Fix in translation."
        if key == "m3_0234":
            entry["notes"] = "Original ends in {k} alone. Check the extra skip in show_dialogue."
        yield entry
        offset += len(raw) + 2


# Inclusive word addresses. The credits alternate a style word and a pointer.
TABLES = (
    ("schedule", 0x800684CC, 0x800684E4),
    ("weekday", 0x80068520, 0x80068538),
    ("ability", 0x80068564, 0x80068570),
    ("personality", 0x80068594, 0x800685B0),
    ("job", 0x80068694, 0x800686A4),
    ("job_label", 0x800AD96C, 0x800AD970),
    ("gift", 0x80068788, 0x800687D4),
    ("price", 0x800ADA04, 0x800ADA04),
    ("location", 0x80068848, 0x80068854),
    ("credits", 0x8006887C, 0x800691DC),
    ("card", 0x8006CF14, 0x8006CF70),
    ("card", 0x800ADB14, 0x800ADB18),
    ("calendar", 0x8006CFF0, 0x8006D06C),
    ("weekday", 0x8006D070, 0x8006D088),
    ("keyboard", 0x8006D128, 0x8006D4E4),
    ("prompt", 0x8006D4E8, 0x8006D4F8),
    ("date_grid", 0x8006D4FC, 0x8006D574),
)

# Groups with no data pointers. Also scan for code references to table strings.
LITERALS = {
    "format": (0x80010070, 0x800AD94C, 0x800AD954, 0x800ADAA8, 0x800ADAB0),
    "error": (0x80011E9C, 0x80011EB8),
    "card_title": (0x8006CF74,),
    "date": (0x80012CB8,),
    "debug": (0x80012CC8, 0x80012CD4, 0x80012CE4, 0x80012CF0, 0x80012CFC),
    "default_name": (0x80012DCC, 0x80012DD4),
    "default_date": (0x800AE050, 0x800AE058),
    "default_blood": (0x800AE060,),
}


def file_offset(address):
    return address - BASE + 0x800


def literal_refs(exe):
    """LUI rt,hi followed by ADDIU rd,rt,lo. The low immediate is signed."""
    for pc in range(0x80014D2C, 0x80068468, 4):
        hi, lo = unpack_from("<II", exe, file_offset(pc))
        if hi >> 21 == 0x1E0 and lo >> 26 == 9 and (hi >> 16 & 31) == (lo >> 21 & 31):
            yield ((hi & 0xFFFF) << 16) + (lo & 0x7FFF) - (lo & 0x8000), pc


def executable(exe, lang):
    groups = defaultdict(list)
    pointers = defaultdict(list)
    code = defaultdict(list)
    for box, first, last in TABLES:
        for ptr in range(first, last + 1, 8 if box == "credits" else 4):
            target, = unpack_from("<I", exe, file_offset(ptr))
            pointers[target].append(f"{ptr:08X}")
            if box not in groups[target]:
                groups[target].append(box)
    for box, addresses in LITERALS.items():
        for target in addresses:
            groups[target].append(box)
    for target, pc in literal_refs(exe):
        if target in groups:
            code[target].append(f"{pc:08X}")
    for address, boxes in sorted(groups.items()):
        if not (pointers[address] or code[address]):
            raise ValueError(f"Unreferenced literal at {address:08X}")
        start = file_offset(address)
        raw = exe[start:exe.index(0, start)]
        # Budget excludes the NUL. Never consume the nonzero bytes after CD.
        limit = {0x8006CF74: 63, 0x800AD9EC: 4}.get(address, len(raw) | 3)
        note = ""
        if not raw:
            note = "Credits spacer"
        elif boxes == ["format"]:
            note = "Engine format string"
        entry = row(f"e{address:08X}", raw, boxes[0], lang, limit=limit,
                    note=note, data=bool(note))
        entry.update(ptr=pointers[address], lui=code[address])
        if len(boxes) > 1:
            entry["also"] = boxes[1:]
        yield entry


def banks(tree, lang="en"):
    if not re.fullmatch("[a-z]{2}", lang) or lang in ("id", "jp"):
        raise ValueError("Use a two-letter target language code")
    for route in DIARY:
        name = f"MESS0{route}"
        payload, = bdp.unpack((tree / "EVENT" / (name + ".BDP")).read_bytes())
        yield name, list(messages(payload, route, lang))
    yield "exe", list(executable((tree / "SLPS_003.93").read_bytes(), lang))


def dump(tree, out, lang="en"):
    out.mkdir(exist_ok=True, parents=True)
    for name, entries in banks(tree, lang):
        path = out / f"{name}.json"
        if path.exists():
            print(f"Keeping existing {path}")
            continue
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(entries, stream, indent=1, ensure_ascii=False)
            stream.write("\n")
        print(f"{path}: {len(entries)} entries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=SCRIPT)
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()
    with TemporaryDirectory() as tmp:
        build.unpack(Path(tmp))
        dump(Path(tmp) / "tree", args.out, args.lang)
