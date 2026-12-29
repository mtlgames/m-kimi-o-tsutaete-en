"""Phase 4. Verify the committed script against the original, never a build tree."""
import json
import re
import sys
from collections import Counter
from pathlib import Path
from struct import unpack_from

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import bdp
import build
import extract


@pytest.fixture(scope="module")
def tree(tmp_path_factory):
    stage = tmp_path_factory.mktemp("original")
    build.unpack(stage)
    return stage / "tree"


@pytest.fixture(scope="module")
def script(tree):
    result = {}
    for name, original in extract.banks(tree):
        entries = json.loads((extract.SCRIPT / f"{name}.json").read_text(encoding="utf-8"))
        assert len(entries) == len(original)
        for row, source in zip(entries, original):
            # Layout, notes, translations and duplicate overrides can evolve.
            for field in ("id", "jp", "slot", "offset", "ptr", "lui"):
                assert row.get(field) == source.get(field), (name, source["id"], field)
            assert isinstance(row["en"], str)
            if source["status"] == "data":
                assert row["status"] == "data" and not row["en"]
            assert not re.search(r"\[[0-9A-F]{2}\]", row["jp"]), row["id"]
        result[name] = entries
    return result


def test_message_banks(tree, script):
    controls = Counter()
    unique = set()
    for route, count in enumerate((1387, 1339, 1357, 1335), 1):
        name = f"MESS0{route}"
        records = script[name]
        assert len(records) == count
        payload = bytearray(f"@MES951201\r\n{count}\r\n".encode())
        for index, row in enumerate(records):
            assert row["id"] == f"m{route}_{index:04d}"
            assert (row["slot"], row["offset"]) == (index, len(payload))
            jp = row["jp"]
            if index < 230:
                assert jp == script["MESS01"][index]["jp"]
            if row.get("dup"):
                assert row["dup"] == f"m1_{index:04d}" and index < 230
            if re.fullmatch("[！？　。・…、]+", jp):
                assert row["status"] != "data"
            unique.add(jp)
            controls.update(re.findall(r"\{\w+\}", jp))
            if "{k}" in jp.replace("{k}{n}", ""):
                assert row["id"] == "m3_0234" and jp.endswith("{k}")
            payload.extend(extract.JP.encode(jp) + b"\r\n")
        # Includes all separators, archive header, checksum and alignment bytes.
        assert bdp.pack([bytes(payload)]) == (tree / "EVENT" / f"{name}.BDP").read_bytes()
    assert len(unique) == 4325
    assert controls == {"{n}": 16665, "{k}": 3719, "{K}": 1, "{tab}": 57,
                        "{x00}": 2930, "{x01}": 4}


# Independently mapped physical extents [start, end), including NUL and zero fill.
# Among other gaps, 800AD9F1 starts unrelated data immediately after the CD item.
EXTENTS = (
    (0x8001002C, 0x80010050), (0x80010070, 0x80010080),
    (0x80010124, 0x80010160), (0x80010178, 0x800101A8),
    (0x800101D8, 0x800101E4), (0x800102BC, 0x80010D58),
    (0x80011E9C, 0x80011EE0), (0x800126A8, 0x800128A4),
    (0x80012CB8, 0x80012DE0), (0x8006CF74, 0x8006CFB4),
    (0x800AD8A8, 0x800AD93C), (0x800AD94C, 0x800AD958),
    (0x800AD95C, 0x800AD96C), (0x800AD974, 0x800AD9F1),
    (0x800AD9FC, 0x800ADA04), (0x800ADA10, 0x800ADA28),
    (0x800ADA48, 0x800ADA74), (0x800ADAA8, 0x800ADAB8),
    (0x800ADB30, 0x800ADBCC), (0x800ADBD8, 0x800AE040),
    (0x800AE050, 0x800AE068),
)
TEXT = {i for start, end in EXTENTS for i in range(start, end)}


def test_exe_ranges_and_references(tree, script):
    exe = (tree / "SLPS_003.93").read_bytes()[0x800:]
    base = 0x80010000
    covered = set()
    ptrs, pairs = {}, {}
    assert len(script["exe"]) == 497
    for row in script["exe"]:
        address = int(row["id"][1:], 16)
        offset = address - base
        length = row["max"] + 1
        slot = range(address, address + length)
        assert covered.isdisjoint(slot)
        covered.update(slot)
        encoded = extract.JP.encode(row["jp"]) + b"\0"
        assert encoded.ljust(length, b"\0") == exe[offset:offset + length], row["id"]
        assert row["ptr"] or row["lui"]
        for ptr in row["ptr"]:
            ptrs[int(ptr, 16)] = address
        for pc in row["lui"]:
            pairs[int(pc, 16)] = address
    assert covered == TEXT
    # Search data at every byte boundary, independently of the declared tables.
    found = {}
    for start, end in [(base, 0x80014D2C), (0x8006846C, 0x8006DE24),
                       (0x80093938, 0x800AE124)]:
        for pos in range(start, end - 3):
            dest, = unpack_from("<I", exe, pos - base)
            if dest in TEXT:
                found[pos] = dest
    assert len(found) == 700 and ptrs == found
    refs = {pc: addr for addr, pc in extract.literal_refs((tree / "SLPS_003.93").read_bytes())
            if addr in TEXT}
    assert len(refs) == 22 and pairs == refs
    for pc, address in pairs.items():
        hi, lo = unpack_from("<II", exe, pc - base)
        assert hi & 0xFFE00000 == 0x3C000000 and lo >> 26 == 9
        assert hi >> 16 & 31 == lo >> 21 & 31
        assert (hi & 65535) == (address + 0x8000) >> 16
        assert (lo & 65535) == (address & 65535)


def test_unmasked_scan(tree):
    # Search at odd offsets too. Look through graphics and other binary blocks
    # before classifying accidental matches by file type.
    names = "うえの こうすけ 神谷 武蔵野 羽田 赤坂 真弓 みゆき 高美 川崎"
    kana = rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]|\x81\x5b){3,}"
    pattern = re.compile(b"|".join([kana, *(re.escape(s.encode("cp932")) for s in names.split())]))
    exe = (tree / "SLPS_003.93").read_bytes()[0x800:]
    outside = {m.start() + 0x80010000 for m in pattern.finditer(exe)
               if m.start() + 0x80010000 not in TEXT}
    assert outside == {0x80093F95, 0x8009403B}  # sequential kana conversion tables
    blocks = compressed = 0
    matched = set()
    for path in tree.rglob("*.BDP"):
        for i, data in enumerate(bdp.unpack(path.read_bytes())):
            blocks += 1
            if data.startswith(bdp.F1):
                data = bdp.decompress(data)
                compressed += 1
            if pattern.search(data):
                if data.startswith(b"\x10\0\0\0"):  # TIM pixel data
                    continue
                matched.add((path.relative_to(tree).as_posix(), i))
    assert (blocks, compressed) == (660, 313)
    assert matched == {(f"EVENT/MESS0{route}.BDP", 0) for route in range(1, 5)}
    assert not pattern.search((tree / "DIARY00/M_ICON.TIM").read_bytes())


def test_unknown_byte_and_controls():
    raw = b"\x81\x45\x01/n/x00/P12\x82\xa0"
    jp, used = extract.JP.decode(raw, length=len(raw))
    assert jp == "・[01]{n}{x00}{P:3132}あ"
    assert used == len(raw) and extract.JP.encode(jp) == raw


def test_dump_keeps_existing_banks(tree, tmp_path):
    edited = tmp_path / "MESS01.json"
    edited.write_bytes(b'[{"en":"Keep this translation."}]')
    extract.dump(tree, tmp_path, lang="fr")
    assert json.loads(edited.read_bytes()) == [{"en": "Keep this translation."}]
    assert json.loads((tmp_path / "exe.json").read_bytes())[0]["fr"] == ""
