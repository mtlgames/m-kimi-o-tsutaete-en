"""The disc check must see what is missing or stale in a built tree, and a write or hook nobody declared."""
import shutil
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build
import check_build
import english
import extract
import layout


@pytest.fixture(scope="module")
def trees(tmp_path_factory):
    """(original tree, English tree) from the dump."""
    folder = tmp_path_factory.mktemp("disc")
    build.unpack(folder)
    old, new = folder / "tree", folder / "english"
    shutil.copytree(old, new)
    english.patch_tree(new)
    return old, new


def test_readback_finds_missing_translations_and_stale_pointers(trees):
    old, new = trees
    problems, counts = check_build.readback(old, new)
    assert not problems
    assert counts == check_build.COUNTS
    # The three losses an outside review injected, which the old range check let through.
    for name in ("EVENT/MESS01.BDP", "DIARY00/OPENING.BDP"):
        shutil.copy(old / name, new / name)
    at = extract.file_offset(0x800684D8)  # the pointer to "Part-Time Job"
    exe = bytearray((new / check_build.EXE).read_bytes())
    exe[at:at + 4] = (old / check_build.EXE).read_bytes()[at:at + 4]
    (new / check_build.EXE).write_bytes(exe)
    problems = "\n".join(check_build.readback(old, new)[0])
    assert "EVENT/MESS01.BDP: 1332 messages" in problems
    assert "DIARY00/OPENING.BDP" in problems
    assert "e80010038 'Part-Time Job'" in problems


def test_an_undeclared_write_and_a_branch_into_a_hook_fail(trees, monkeypatch, tmp_path):
    old, _ = trees
    exe = (old / check_build.EXE).read_bytes()
    assert not check_build.site_problems(exe)
    listed = check_build.sites()
    # The first version of the slash hook replaced two words; 8003061C branches to the second.
    two = {**listed, 0x80030638: (exe[extract.file_offset(0x80030638):][:8], "english.asm")}
    monkeypatch.setattr(check_build, "sites", lambda: two)
    assert any("8003061C lands at 8003063C" in p for p in check_build.site_problems(exe))
    monkeypatch.setattr(check_build, "sites", lambda: {a: v for a, v in listed.items() if a != 0x8001C824})
    assert any("hook site 8001C824" in p for p in check_build.site_problems(exe))
    # A byte changed behind the patch steps' back.
    built = tmp_path / "built.exe"
    shutil.copy(old / check_build.EXE, tmp_path / check_build.EXE)
    english.patch_exe(tmp_path)
    stray = bytearray((tmp_path / check_build.EXE).read_bytes())
    stray[extract.file_offset(0x80020000)] ^= 1
    built.write_bytes(stray)
    assert check_build.write_problems(old / check_build.EXE, built, tmp_path)


@pytest.mark.parametrize("address, caught_by", [(0x80020000, "ranges"), (layout.ADVANCE + 0x41, "writes")])
def test_a_patcher_that_writes_wrong_in_both_passes_fails(trees, monkeypatch, tmp_path, address, caught_by):
    """The build and the replay run the same faulty step: a stray byte (outside every declared range), or a second
    write over its own advance table (inside one)."""
    old, _ = trees
    original = old / check_build.EXE
    justify = layout.justify

    def faulty(exe, base):
        justify(exe, base)
        exe[address - base] ^= 1

    monkeypatch.setattr(layout, "justify", faulty)
    shutil.copy(original, tmp_path / check_build.EXE)
    english.patch_exe(tmp_path)
    built = tmp_path / "built.exe"
    shutil.move(tmp_path / check_build.EXE, built)
    ranges = check_build.range_problems(original, built)
    writes = check_build.write_problems(original, built, tmp_path)
    if caught_by == "ranges":
        assert any(f"{extract.file_offset(address):06X}" in p for p in ranges)
    else:
        assert not ranges
        assert any("overlaps" in p for p in writes)


def test_an_asm_file_that_writes_a_byte_twice_gives_overlapping_blocks(tmp_path):
    (tmp_path / "SLPS_003.93").write_bytes(bytes(64))
    asm = tmp_path / "twice.asm"
    asm.write_text('.psx\n.open "SLPS_003.93", 0x8000F800\n.org 0x8000F800\n .word 1, 2\n .halfword 3\n'
                   '.org 0x8000F804\n nop\n.close\n', encoding="ascii")
    assert english.assemble(tmp_path, asm) == [[0, 10], [4, 8]]


def test_fit_keeps_printf_widths():
    date = {r["id"]: r for r in check_build.script("exe")}["e80012CB8"]
    assert not layout.row_problems(date, date["en"])
    for wrong in ("%06d/%06d (%s)", "%d/%d (%s)", "%.6d%2d/%2d (%s)"):
        assert layout.row_problems(date, wrong), wrong


def test_fit_covers_every_field():
    rows = {r["id"]: r for r in check_build.script("exe")}
    assert layout.row_problems(rows["e80012DA0"], "W" * 60)
    assert layout.row_problems(rows["e80012DD4"], "W" * 15)
    assert layout.row_problems(rows["e80011EB8"], "Number [%d] is undefined, the maximum is [%d]!!!!")
    assert layout.row_problems(rows["e80011EB8"], "No %d.")  # a lost argument
    assert layout.row_problems(rows["e8001288C"], "Slot number")
    assert layout.row_problems({"id": "e0", "box": "new_box"}, "Hi")
    assert not [r["id"] for r in rows.values() if r["en"] and layout.row_problems(r, r["en"])]
    days = {r["en"] for r in rows.values() if r["box"] == "weekday" and r["en"]}
    assert max(map(layout.px, days)) == layout.px(layout.ARGUMENTS["e80012CB8"][2])
