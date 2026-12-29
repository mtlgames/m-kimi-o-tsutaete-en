"""Reproducible English engine stress disc. Always start with a fresh unpack."""
from struct import pack, unpack_from
import subprocess

import bdp
import build
import extract

QA = build.ROOT / "work/qa/marker"
ASM = build.ROOT / "tools/english.asm"
ARMIPS = build.ROOT / "tools/armips/armips.exe"
POOL = 0x80088000
LIMIT = 0x80093000
KEYS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
TORTURE = "".join(map(chr, range(32, 127))) + "  End!"
WIDTH = dict(schedule=26, job=16, job_label=7, weekend=16, price=7, gift=16, empty_slot=8,
             location=16, credits=44, card=22, weekday=2, diary_weekday=2)
# These bytes are input values (compared, copied or used as numeric indices).
INPUT = {"keyboard", "calendar", "date_grid", "default_date", "default_blood"}
INTERNAL = {"debug", "ability", "personality"}


def choices(tree, route):
    """Opcode 1, up to four (condition, result, flags, message) records."""
    data, = bdp.unpack((tree / f"EVENT/EVENT{route}.BDP").read_bytes())
    found = {}
    for offset in range(0x840, len(data)-47, 16):
        v = unpack_from("<24h", data, offset)
        if v[0] != 1 or v[5] or v[8] != -1 or v[12] != -1 or min(v[11], v[15]) <= 0:
            continue
        ids = [x for x in v[11::4] if x > 0]
        for x in ids:
            found[x] = "choice" + str(len(ids))
    return found


def group(row, options=None):
    if options and row["slot"] in options:
        return options[row["slot"]]
    if row["id"] == "e80010154":
        return "weekend"
    if row["id"] in ("e8001288C", "e80012898"):
        return "empty_slot"
    if row["box"] == "weekday" and row["ptr"][0].startswith("8006D"):
        return "diary_weekday"
    return row["box"]


def fill(tag, width):
    if len(tag) > width:
        raise ValueError(tag)
    if len(tag) == width:
        return tag
    return (tag + " The quick brown fox jumps over the lazy dog." * 2)[:width-1] + "W"


def message(row, box):
    tag = "[" + row["id"] + "]"
    if box.startswith("choice"):
        return fill(tag, 40)
    if box in ("diary", "response"):
        count = 12 if box == "diary" else 4
        return "/n".join(fill(tag + str(i+1), 17 if i in (1, 6, 7) else 18) for i in range(count))
    if row["id"] == "m1_0231":
        s = TORTURE.replace("/", "\x7f")
        return tag + s[:31] + "/n" + s[31:71] + "/n" + s[71:]
    jp = row["jp"]
    count = jp.count("{k}{n}") + jp.count("{K}{n}") + 1 + (row["id"] == "m1_0590")
    pages = []
    for i in range(count):
        first = fill(tag + f" p{i+1}", 40)
        if "{x00}" in jp:
            first = fill(tag + " ", 31) + "/x00!"
        pages.append(first + "/n" + fill("Odd", 39) + "/n" + fill("Last", 39))
    return "/k/n".join(pages) + ("/k" if jp.endswith("{k}") else "")


def exe_marker(row, number):
    box = group(row)
    tag = KEYS[number // 36] + KEYS[number % 36]
    if box in INPUT:
        return row["jp"]
    if box == "default_name":
        return "Ｕｅｎ" if row["jp"] == "うえの" else "Ｋｏｕｓ"
    if box == "card_title":
        return "［Ｍ５］" + "Ｗ" * 27
    if box == "date":
        return "[" + tag + "] %2d-%2d (%s)"
    if box == "prompt":
        return fill("[" + tag + "]", 18) + " " + row["jp"][row["jp"].index("__"):].translate(
            str.maketrans({"月": "Mo", "日": "Dy", "型": "Ty"}))
    if box == "error":
        return "[" + tag + "] " + ("%d of %d" if "%d" in row["jp"] else "Missing newline")
    width = WIDTH[box]
    return fill(tag if width < 4 else "[" + tag + "]", width)


def relocate(exe, row, raw, cursor):
    """Preserve original storage when possible. Grow into the Level 2 font only."""
    off = extract.file_offset
    address = int(row["id"][1:], 16)
    if b"\0" in raw:
        raise ValueError(row["id"])
    if len(raw) > row["max"]:
        address = cursor
        cursor = (address + len(raw) + 4) & ~3
        if cursor > LIMIT or not (row["ptr"] or row["lui"]):
            raise ValueError(f"No room for {row['id']}")
        for ref in row["ptr"]:
            pos = off(int(ref, 16))
            exe[pos:pos+4] = pack("<I", address)  # slice writes, not pack_into: english.Exe logs them
        for ref in row["lui"]:
            pos = off(int(ref, 16))
            exe[pos:pos+2] = pack("<H", (address + 0x8000) >> 16)
            exe[pos+4:pos+6] = pack("<H", address & 0xffff)
    start = off(address)
    exe[start:start+len(raw)+1] = raw + b"\0"
    return cursor


def patch_tree(tree):
    QA.mkdir(parents=True, exist_ok=True)
    rows = []
    for bank, entries in extract.banks(tree):
        if bank == "exe":
            path = tree / "SLPS_003.93"
            subprocess.run([ARMIPS, ASM, "-erroronwarning"], cwd=tree, check=True)
            exe = bytearray(path.read_bytes())
            cursor = POOL
            for n, r in enumerate(entries):
                if r["status"] == "data" or r["box"] in INTERNAL:
                    continue
                text = exe_marker(r, n)
                cursor = relocate(exe, r, text.encode("cp932"), cursor)
                rows.append((r, group(r), text))
            path.write_bytes(exe)
            print(f"EXE relocated {cursor - POOL} bytes")
        else:
            path = tree / "EVENT" / (bank + ".BDP")
            payload, = bdp.unpack(path.read_bytes())
            lines = payload.split(b"\r\n")
            options = choices(tree, int(bank[-1]))
            for r in entries:
                if r["status"] == "data":
                    continue
                box = group(r, options)
                text = message(r, box)
                raw = text.encode("ascii")
                if len(raw) + text.count("/x00") * 4 >= 2048:
                    raise ValueError(r["id"])
                lines[2 + r["slot"]] = raw
                rows.append((r, box, text))
            data = bdp.pack([b"\r\n".join(lines)])
            print(bank, len(payload), "->", len(data))
            path.write_bytes(data)
    with (QA / "markers.tsv").open("w", encoding="utf8") as f:
        for r, box, text in rows:
            print(r["id"], box, text, sep="\t", file=f)
