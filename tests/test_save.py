"""Unit tests for tools/debug/save.py (save editor & checksum recomputation)."""
from __future__ import annotations

import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "debug"))
import save as save_mod  # noqa: E402


def make_synthetic_mcd() -> bytes:
    mcd = bytearray(save_mod.MCD_SIZE)
    mcd[0:2] = b"MC"
    # Directory entry 1: BISLPS-00393
    d1 = 0x80
    struct.pack_into("<II", mcd, d1, 0x51, 0x2000)
    mcd[d1 + 10 : d1 + 10 + len(save_mod.SAVE_FILENAME)] = save_mod.SAVE_FILENAME
    # Block 1 header
    blk = bytearray(save_mod.BLOCK_SIZE)
    blk[0:4] = b"SC\x13\x01"
    so = save_mod.slot_offset(0)
    blk[so + save_mod.OFF_ROUTE] = 0
    blk[so + save_mod.OFF_CAL + 0] = 10
    blk[so + save_mod.OFF_CAL + 1] = 6
    blk[so + save_mod.OFF_CAL + 7] = 5
    save_mod.fix_checksums(blk)
    mcd[save_mod.BLOCK_SIZE : save_mod.BLOCK_SIZE * 2] = blk
    return bytes(mcd)


def test_checksum_roundtrip_and_edits():
    base = make_synthetic_mcd()
    blk = base[save_mod.BLOCK_SIZE : save_mod.BLOCK_SIZE * 2]
    assert save_mod.verify_checksums(blk)

    edited = save_mod.edit_save(
        base,
        slot=0,
        surname="テスト",
        given="タロウ",
        route=3,
        day=70,
        money=99999,
        stats=99,
        personality=88,
        feeling=90,
        progress=85,
        items=[0, 1, 2, 3, 4],
        clear_flags=0x07,
        diary_pairs=[(1000, 1001), (1002, 1003)],
    )
    eblk = edited[save_mod.BLOCK_SIZE : save_mod.BLOCK_SIZE * 2]
    assert save_mod.verify_checksums(eblk)
    so = save_mod.slot_offset(0)
    assert eblk[so + save_mod.OFF_ROUTE] == 3
    assert eblk[so + save_mod.OFF_CAL + 0] == 12
    assert eblk[so + save_mod.OFF_CAL + 1] == 10
    assert eblk[so + save_mod.OFF_CAL + 7] == 70
    assert struct.unpack_from("<I", eblk, so + save_mod.OFF_MONEY)[0] == 99999
    assert eblk[save_mod.CLEAR_FLAGS_OFF + 3] == 0x07
    assert struct.unpack_from("<I", eblk, so + save_mod.OFF_ITEM_CNT)[0] == 5

    # Flipping a payload byte invalidates the checksum
    corrupted = bytearray(eblk)
    corrupted[so + save_mod.OFF_MONEY] ^= 1
    assert not save_mod.verify_checksums(bytes(corrupted))


def test_real_base_mcd_if_present():
    p = ROOT / "work" / "saves" / "base.mcd"
    if not p.exists():
        pytest.skip("work/saves/base.mcd not present")
    mcd = p.read_bytes()
    blk_idx = save_mod.find_save_block(mcd)
    blk = mcd[blk_idx * save_mod.BLOCK_SIZE : (blk_idx + 1) * save_mod.BLOCK_SIZE]
    assert save_mod.verify_checksums(blk)
