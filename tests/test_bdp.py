"""Small independent format examples for edited archives and F1 streams."""
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import bdp


def test_resize_entry_and_detect_corruption():
    entries = bdp.unpack(bdp.pack([b"old", b"next"]))
    entries[0] = b"longer"
    packed = bdp.pack(entries)
    assert struct.unpack_from("<4I", packed, 16) == (0, 6, 8, 4)
    assert packed[32:] == b"longer\0\0next"
    assert bdp.unpack(packed) == entries
    with pytest.raises(ValueError, match="checksum"):
        bdp.unpack(packed[:-1] + b"!")


def test_overlapping_max_length():
    # One literal followed by a 131-byte copy at distance one.
    stream = bytes.fromhex("f1000000 84000000 4000 41 7f00")
    assert bdp.decompress(stream) == b"A" * 132
    assert bdp.compress(b"A" * 132) == stream


@pytest.mark.parametrize("extra, reference", [(b"", b"\x00\xff"), (b"x", b"\x80\x00\x00")])
def test_short_and_long_distance_boundary(extra, reference):
    payload = bytes(range(256)) + extra + bytes(range(4))
    stream = bdp.compress(payload)
    assert stream.endswith(reference)
    assert bdp.decompress(stream) == payload
