"""Fresh unpack, no edits, rebuild. Exercise the archive codecs on that same dump."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import bdp
import build


@pytest.fixture(scope="module")
def stage():
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        build.unpack(path)
        yield path


def msf(sectors):
    minutes, remainder = divmod(sectors, 60 * 75)
    seconds, frames = divmod(remainder, 75)
    return f"{minutes:02}:{seconds:02}:{frames:02}"


def test_rebuilt_disc(stage):
    cue = stage / "out/identity.cue"
    build.repack(stage, cue)
    image = cue.with_suffix(".bin")
    layout = [f'FILE "{image.name}" BINARY', "TRACK 01 MODE2/2352", "INDEX 01 00:00:00"]
    with image.open("rb") as rebuilt:
        for number in range(1, 6):
            original = build.CUE.parent / f"{build.DISC} (Track {number}).bin"
            if number > 1:
                sector = rebuilt.tell() // 2352
                layout.extend([f"TRACK {number:02} AUDIO", f"INDEX 00 {msf(sector)}",
                               f"INDEX 01 {msf(sector + 150)}"])
            with original.open("rb") as source:
                while block := source.read(1024 * 1024):
                    if rebuilt.read(len(block)) != block:
                        pytest.fail(f"Track {number} differs in block at {source.tell() - len(block):#x}")
        assert not rebuilt.read(1), "extra data after Track 5"
    assert [s.strip() for s in cue.read_text().splitlines()] == layout


def check_archive(path):
    original = path.read_bytes()
    entries = bdp.unpack(original)
    if bdp.pack(entries) != original:
        raise AssertionError(f"{path} did not repack byte-for-byte")
    compressed = 0
    for i, entry in enumerate(entries):
        if entry.startswith(bdp.F1):
            payload = bdp.decompress(entry)
            if bdp.decompress(bdp.compress(payload)) != payload:
                raise AssertionError(f"{path}[{i}] changed after recompression")
            compressed += 1
    return compressed


def test_all_archives(stage):
    paths = sorted((stage / "tree").rglob("*.BDP"))
    assert len(paths) == 393
    with ProcessPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(check_archive, paths)) == 313
