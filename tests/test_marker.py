"""Field, page and byte limits for the English engine."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import marker
from widths import check_fit, rendered


def test_line_budgets():
    page = "\n".join(["W"*40, "W"*40, "W"*39])
    check_fit("test", "dialogue", page + "\f" + page, 40)
    for text in (page + "W", page + "\na", rendered("W"*33 + "{x00}", "dialogue")):
        with pytest.raises(ValueError):
            check_fit("test", "dialogue", text, 40)
    with pytest.raises(ValueError):
        check_fit("test", "choice4", "a\nb", 40)
    with pytest.raises(ValueError):
        check_fit("test", "diary", "a\n"*6 + "W"*18, 18)
    with pytest.raises(ValueError):
        check_fit("test", "response", "a\n"*4 + "a", 18)


def test_literal_slash_and_page_waits():
    ascii_row = {"id": "m1_0231", "jp": ""}
    line = marker.message(ascii_row, "dialogue")
    assert "/" not in line.replace("/n", "")
    assert line.replace("/n", "").replace("\x7f", "/").endswith(marker.TORTURE)
    row = {"id": "m1_0627", "jp": "a{K}{n}b{k}{n}c"}
    assert marker.message(row, "dialogue").count("/k/n") == 2
    row = {"id": "m3_0234", "jp": "a{k}{n}b{k}"}
    assert marker.message(row, "dialogue").endswith("/k")


def test_relocation_preserves_sign_and_terminator():
    exe = bytearray(extract.file_offset(marker.LIMIT))
    # lui a1,0x8001 / addiu a1,a1,0x2cb8
    at = extract.file_offset(0x800257C0)
    exe[at:at+8] = bytes.fromhex("0180053cb82ca524")
    row = {"id": "e80012CB8", "max": 3, "ptr": [], "lui": ["800257C0"]}
    assert marker.relocate(exe, row, b"long", marker.POOL) == marker.POOL + 8
    assert (marker.POOL, 0x800257C0) in extract.literal_refs(exe)
    assert exe.startswith(b"long\0", extract.file_offset(marker.POOL))
    with pytest.raises(ValueError):
        marker.relocate(exe, row, b"long", marker.LIMIT)
