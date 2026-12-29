"""Save editor for m [emu]: Kimi o Tsutaete (PS1, SLPS-00393) memory card (.mcd).

Reads a game-written base PS1 memory card containing `BISLPS-00393` (default: work/saves/base.mcd),
edits slot fields (player name, birthday, blood type, stats, personality, money, route, calendar day,
heroine affection/progress/humor, inventory items, diary history, clear flags), recomputes the
game's 12-word (hash9, hash21) chunk checksum block (SLPS_003.93 0x80020FD0), and writes the result.

Usage:
    python -X utf8 tools/debug/save.py work/saves/base.mcd work/saves/out.mcd --slot 0 --route 1 --day 40 --money 50000
    python -X utf8 tools/debug/save.py work/saves/base.mcd --info
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MCD_SIZE = 131072
BLOCK_SIZE = 8192
DIR_ENTRY_SIZE = 128
SAVE_FILENAME = b"BISLPS-00393"

# Offsets inside the 8192-byte save block (verified against SLPS_003.93 0x800208DC / 0x80020FD0 / 0x80022858)
HEADER_SIZE = 0x200       # PS1 SC header + 3-frame M_ICON.TIM
CSUM_OFF = 0x200          # 256-byte checksum block (0x200..0x2FF)
CSUM_SIZE = 0x100
DATA_OFF = 0x300          # Payload begins here in the block (maps to buf[0x200..])
BUF_TOTAL_LEN = 0x1448    # Length passed to 0x800208DC / 0x80020FD0 (0x200 header + 0x1248 payload)
PAYLOAD_LEN = BUF_TOTAL_LEN - HEADER_SIZE  # 0x1248

CLEAR_FLAGS_OFF = DATA_OFF + 0x000  # 4 bytes -> RAM 0x800AE300 (bit0..2 clear flags at +3 = 0x800AE303)
SLOT_BASE = DATA_OFF + 0x004        # 3 slots, stride 0x56C
SLOT_STRIDE = 0x56C
SLOT_COUNT = 3

# Offsets inside each 0x56C-byte slot (see tools/debug/save_layout.md)
OFF_PLAYER = 0x000        # 0x44 B -> 0x800C2FD0
OFF_SURNAME = 0x000       # char[10]
OFF_GIVEN = 0x00A         # char[10]
OFF_BMONTH = 0x014        # u8 (1..12)
OFF_BDAY = 0x015          # u8 (1..31)
OFF_BLOOD = 0x016         # u8 (0=A, 1=B, 2=O, 3=AB)
OFF_ACADEMICS = 0x017     # u8 (0..99)
OFF_ATHLETICS = 0x018     # u8 (0..99)
OFF_STAMINA = 0x019       # u8 (0..99)
OFF_APPEARANCE = 0x01A    # u8 (0..99)
OFF_PERS = 0x01B          # 8x u8: kindness, strictness, passion, calm, devotion, pride, realism, idealism
OFF_ROUTE = 0x025         # u8 (0..3; 0xFF = empty slot)
OFF_SICK = 0x027          # u8
OFF_MONEY = 0x028         # u32
OFF_NPCS = 0x044          # 16 B -> 0x800C36F8 (4 heroines x [feeling0, Progress, humor, LastFace])
OFF_CAL = 0x084           # 16 B -> 0x800C35F0 (month, day, hour, ?, school_day, dow, ?, day_idx, event, branch, diary_cnt)
OFF_DIARY = 0x094         # 0x4B0 B -> 0x800D00C4 (diary entries, 10 B stride)
OFF_DATE_FLAG = 0x544     # 4 B -> 0x800AE3EC
OFF_ITEMS = 0x548         # 16 B -> 0x80068838 (owned gift item IDs)
OFF_ITEM_CNT = 0x558      # u32 -> 0x800AD9F4

ROUTE_NAMES = ("Takami Kamiya", "Kaoru Musashino", "Miyuki Haneda", "Mayumi Akasaka")
CALENDAR_DAYS = [
    # Standard 92-day schedule (10/1..12/31) for 1996-style in-game calendar; exact month/day/dow read from slot or computed
    # Oct: 31 days (idx 0..30), Nov: 30 days (idx 31..60), Dec: 31 days (idx 61..91)
]
for _m, _n in ((10, 31), (11, 30), (12, 31)):
    for _d in range(1, _n + 1):
        CALENDAR_DAYS.append((_m, _d))


def find_save_block(mcd: bytes) -> int:
    """Return the 1-based block index (1..15) holding BISLPS-00393, or raise ValueError."""
    if len(mcd) != MCD_SIZE or mcd[:2] != b"MC":
        raise ValueError("Not a valid 128 KB PS1 memory card image (.mcd)")
    for blk in range(1, 16):
        entry = mcd[blk * DIR_ENTRY_SIZE : (blk + 1) * DIR_ENTRY_SIZE]
        state = struct.unpack_from("<I", entry, 0)[0]
        name = entry[10:30].split(b"\x00", 1)[0]
        if state == 0x51 and name == SAVE_FILENAME:
            return blk
    raise ValueError(f"Save file {SAVE_FILENAME.decode()} not found in memory card")


def compute_checksums(block: bytes) -> list[int]:
    """Compute the 12 u32 hash words matching SLPS_003.93 0x80020FD0."""
    buf = block[0:HEADER_SIZE] + block[DATA_OFF : DATA_OFF + PAYLOAD_LEN]
    assert len(buf) == BUF_TOTAL_LEN
    out: list[int] = []
    a3 = 0
    t0 = 0
    for idx, b in enumerate(buf, 1):
        a3 = (a3 * 9 + b) & 0xFFFFFFFF
        t0 = (t0 * 21 + b) & 0xFFFFFFFF
        if (idx & 0x3FF) == 0:
            out.extend((a3, t0))
            a3 = 0
            t0 = 0
    if len(buf) & 0x3FF:
        out.extend((a3, t0))
    return out


def verify_checksums(block: bytes) -> bool:
    want = compute_checksums(block)
    got = list(struct.unpack_from(f"<{len(want)}I", block, CSUM_OFF + 4))
    return want == got


def fix_checksums(block: bytearray) -> None:
    hashes = compute_checksums(bytes(block))
    struct.pack_into("<I", block, CSUM_OFF + 0x00, BUF_TOTAL_LEN + CSUM_SIZE)
    struct.pack_into(f"<{len(hashes)}I", block, CSUM_OFF + 0x04, *hashes)
    struct.pack_into("<I", block, CSUM_OFF + 0x7C, BUF_TOTAL_LEN + CSUM_SIZE)


def slot_offset(slot: int) -> int:
    if not (0 <= slot < SLOT_COUNT):
        raise ValueError(f"slot must be 0..{SLOT_COUNT - 1}, got {slot}")
    return SLOT_BASE + slot * SLOT_STRIDE


def write_fixed_sjis(buf: bytearray, off: int, size: int, text: str) -> None:
    raw = text.encode("cp932")
    if len(raw) >= size:
        raise ValueError(f"String {text!r} encodes to {len(raw)} bytes, max {size - 1}")
    buf[off : off + size] = b"\x00" * size
    buf[off : off + len(raw)] = raw


def dump_info(mcd: bytes) -> None:
    blk_idx = find_save_block(mcd)
    blk = mcd[blk_idx * BLOCK_SIZE : (blk_idx + 1) * BLOCK_SIZE]
    title = blk[4:68].split(b"\x00", 1)[0].decode("cp932", errors="replace")
    print(f"Block {blk_idx}: {SAVE_FILENAME.decode()}  title={title!r}  checksum_ok={verify_checksums(blk)}")
    print(f"Global clear flags (0x800AE303): 0x{blk[CLEAR_FLAGS_OFF + 3]:02X}")
    for s in range(SLOT_COUNT):
        so = slot_offset(s)
        route = blk[so + OFF_ROUTE]
        if route >= 4:
            print(f"  Slot {s}: <empty> (route=0x{route:02X})")
            continue
        sur = blk[so + OFF_SURNAME : so + OFF_SURNAME + 10].split(b"\x00", 1)[0].decode("cp932", errors="replace")
        giv = blk[so + OFF_GIVEN : so + OFF_GIVEN + 10].split(b"\x00", 1)[0].decode("cp932", errors="replace")
        money = struct.unpack_from("<I", blk, so + OFF_MONEY)[0]
        m, d = blk[so + OFF_CAL + 0], blk[so + OFF_CAL + 1]
        day_idx = blk[so + OFF_CAL + 7]
        acad, ath, stam, app = blk[so + OFF_ACADEMICS : so + OFF_APPEARANCE + 1]
        feel, prog, hum, _ = blk[so + OFF_NPCS + route * 4 : so + OFF_NPCS + route * 4 + 4]
        item_cnt = struct.unpack_from("<I", blk, so + OFF_ITEM_CNT)[0]
        print(
            f"  Slot {s}: {sur} {giv} | route={route} ({ROUTE_NAMES[route]}) | {m}/{d} (day {day_idx}) | "
            f"{money}Y | stam={stam} acad={acad} ath={ath} app={app} | feel={feel} prog={prog} hum={hum} | items={item_cnt}"
        )


def edit_save(
    mcd_bytes: bytes,
    *,
    slot: int = 0,
    copy_from: int | None = None,
    surname: str | None = None,
    given: str | None = None,
    bmonth: int | None = None,
    bday: int | None = None,
    blood: int | None = None,
    route: int | None = None,
    day: int | None = None,
    money: int | None = None,
    stats: int | None = None,
    personality: int | None = None,
    feeling: int | None = None,
    progress: int | None = None,
    items: list[int] | None = None,
    clear_flags: int | None = None,
    diary_pairs: list[tuple[int, int]] | None = None,
) -> bytes:
    out = bytearray(mcd_bytes)
    blk_idx = find_save_block(mcd_bytes)
    blk_start = blk_idx * BLOCK_SIZE
    blk = bytearray(out[blk_start : blk_start + BLOCK_SIZE])

    so = slot_offset(slot)
    if copy_from is not None:
        src_o = slot_offset(copy_from)
        blk[so : so + SLOT_STRIDE] = blk[src_o : src_o + SLOT_STRIDE]

    if clear_flags is not None:
        blk[CLEAR_FLAGS_OFF + 3] = clear_flags & 0xFF
    if surname is not None:
        write_fixed_sjis(blk, so + OFF_SURNAME, 10, surname)
    if given is not None:
        write_fixed_sjis(blk, so + OFF_GIVEN, 10, given)
    if bmonth is not None:
        blk[so + OFF_BMONTH] = bmonth
    if bday is not None:
        blk[so + OFF_BDAY] = bday
    if blood is not None:
        blk[so + OFF_BLOOD] = blood
    if route is not None:
        if not (0 <= route <= 3):
            raise ValueError("route must be 0..3")
        blk[so + OFF_ROUTE] = route
    cur_route = blk[so + OFF_ROUTE]
    if day is not None:
        if not (0 <= day < len(CALENDAR_DAYS)):
            raise ValueError(f"day must be 0..{len(CALENDAR_DAYS) - 1}")
        m, d = CALENDAR_DAYS[day]
        blk[so + OFF_CAL + 0] = m
        blk[so + OFF_CAL + 1] = d
        blk[so + OFF_CAL + 7] = day
    if money is not None:
        struct.pack_into("<I", blk, so + OFF_MONEY, money)
    if stats is not None:
        for o in range(OFF_ACADEMICS, OFF_APPEARANCE + 1):
            blk[so + o] = stats
    if personality is not None:
        for o in range(OFF_PERS, OFF_PERS + 8):
            blk[so + o] = personality
    if feeling is not None and cur_route < 4:
        blk[so + OFF_NPCS + cur_route * 4 + 0] = feeling
    if progress is not None and cur_route < 4:
        blk[so + OFF_NPCS + cur_route * 4 + 1] = progress
    if items is not None:
        if len(items) > 16:
            raise ValueError("at most 16 owned gift items")
        blk[so + OFF_ITEMS : so + OFF_ITEMS + 16] = b"\x00" * 16
        for i, item_id in enumerate(items):
            blk[so + OFF_ITEMS + i] = item_id & 0xFF
        struct.pack_into("<I", blk, so + OFF_ITEM_CNT, len(items))
    if diary_pairs is not None:
        for i, (m1, m2) in enumerate(diary_pairs):
            struct.pack_into("<hh", blk, so + OFF_DIARY + i * 10, m1, m2)
        struct.pack_into("<h", blk, so + OFF_CAL + 0x0C, len(diary_pairs) - 1)

    fix_checksums(blk)
    out[blk_start : blk_start + BLOCK_SIZE] = blk
    return bytes(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src", help="Source game-written .mcd memory card")
    ap.add_argument("dst", nargs="?", help="Destination .mcd path (omit with --info)")
    ap.add_argument("--info", action="store_true", help="Inspect slots and checksum status")
    ap.add_argument("--slot", type=int, default=0, help="Target save slot 0..2 (default: 0)")
    ap.add_argument("--copy-from", type=int, help="Initialize target slot by copying another slot first")
    ap.add_argument("--surname", help="Player surname (Shift-JIS, <= 9 bytes)")
    ap.add_argument("--given", help="Player given name (Shift-JIS, <= 9 bytes)")
    ap.add_argument("--bmonth", type=int, help="Birthday month (1..12)")
    ap.add_argument("--bday", type=int, help="Birthday day (1..31)")
    ap.add_argument("--blood", type=int, help="Blood type (0=A, 1=B, 2=O, 3=AB)")
    ap.add_argument("--route", type=int, help="Heroine route 0=Takami, 1=Kaoru, 2=Miyuki, 3=Mayumi")
    ap.add_argument("--day", type=int, help="Calendar day index 0 (10/1) .. 84 (12/24)")
    ap.add_argument("--money", type=int, help="Money in yen (e.g. 99999)")
    ap.add_argument("--stats", type=int, help="Set all 4 basic stats (0..99)")
    ap.add_argument("--personality", type=int, help="Set all 8 personality stats (0..99)")
    ap.add_argument("--feeling", type=int, help="Set active heroine feeling0 (0..99)")
    ap.add_argument("--progress", type=int, help="Set active heroine Progress (0..99; >=72 for good ending)")
    ap.add_argument("--items", help="Comma-separated gift item IDs (0..19, up to 16)")
    ap.add_argument("--clear-flags", type=lambda s: int(s, 0), help="Global clear flags byte (0x07 unlocks Route 3)")
    ap.add_argument("--diary", help="Comma-separated msg1:msg2 pairs (e.g. 1000:1001,1002:1003)")
    a = ap.parse_args(argv)

    data = Path(a.src).read_bytes()
    if a.info:
        dump_info(data)
        return 0
    if not a.dst:
        ap.error("dst is required unless --info is set")

    items = [int(x) for x in a.items.split(",") if x.strip()] if a.items else None
    diary_pairs = None
    if a.diary:
        diary_pairs = [tuple(int(y) for y in p.split(":")) for p in a.diary.split(",") if p.strip()]

    edited = edit_save(
        data,
        slot=a.slot,
        copy_from=a.copy_from,
        surname=a.surname,
        given=a.given,
        bmonth=a.bmonth,
        bday=a.bday,
        blood=a.blood,
        route=a.route,
        day=a.day,
        money=a.money,
        stats=a.stats,
        personality=a.personality,
        feeling=a.feeling,
        progress=a.progress,
        items=items,
        clear_flags=a.clear_flags,
        diary_pairs=diary_pairs,
    )
    Path(a.dst).parent.mkdir(parents=True, exist_ok=True)
    Path(a.dst).write_bytes(edited)
    dump_info(edited)
    return 0


if __name__ == "__main__":
    sys.exit(main())
