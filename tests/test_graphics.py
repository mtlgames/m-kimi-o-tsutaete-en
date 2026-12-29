"""The English redraws: every surveyed texture changes, inside its rectangles only, and keeps its size and palettes."""
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import bdp
import build
import gfx
import gfx_rows

TREE = build.ROOT / "work/disc/tree"
pytestmark = pytest.mark.skipif(not (TREE / "SLPS_003.93").is_file(), reason="no unpacked disc")


def test_redraws_stay_in_their_rectangles():
    done = gfx.redraw(TREE)
    assert sum(map(len, done.values())) == 17
    for file, entries in done.items():
        for entry, (name, old, new, rects) in entries.items():
            assert old.px != new.px, (name, file, entry)
            assert not gfx.outside(old, new, rects), (name, file, entry)
            assert len(old.bytes()) == len(new.bytes())


def test_patch_tree_touches_only_the_listed_entries(tmp_path):
    files = {f for rows, _ in gfx_rows.ROWS.values() for f, _ in rows} | {f for f, _ in gfx_rows.RECORDS}
    listed = {pair for rows, _ in gfx_rows.ROWS.values() for pair in rows} | set(gfx_rows.RECORDS)
    for file in [*files, "SLPS_003.93"]:
        (tmp_path / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(TREE / file, tmp_path / file)
    gfx.patch_tree(tmp_path)
    for file in files:
        old, new = (bdp.unpack((root / file).read_bytes()) for root in (TREE, tmp_path))
        assert len(old) == len(new)
        assert {(file, n) for n, (a, b) in enumerate(zip(old, new)) if a != b} == {p for p in listed if p[0] == file}
