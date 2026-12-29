"""Phase 7 check on the English disc: build it, unpack it again and compare it with the original, so that nothing
outside the intended files, byte ranges and archive entries was written. Also fails while docs/polish.md has an
open line.

    python -X utf8 tools/check_build.py
"""
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bdp
import build
import english
import extract
import layout
import marker
from gfx_rows import RECORDS, ROWS

EXE = "SLPS_003.93"
SECTOR = 2352


def asm_ranges(tmp, size):
    """Offsets the .asm patches write: assemble them onto an all-00 and an all-FF image."""
    touched = set()
    for fill in (0, 0xFF):
        folder = tmp / f"fill{fill}"
        folder.mkdir()
        (folder / EXE).write_bytes(bytes([fill]) * size)
        for asm in (marker.ASM, english.VWF, english.NAME):
            subprocess.run([marker.ARMIPS, asm, "-erroronwarning"], cwd=folder, check=True)
        touched.update(i for i, b in enumerate((folder / EXE).read_bytes()) if b != fill)
    return touched


def exe_allowed(tmp, size):
    allowed = asm_ranges(tmp, size)

    def add(address, length):
        start = extract.file_offset(address)
        allowed.update(range(start, start + length))

    add(layout.FONT, 94 * 11)
    add(layout.ADVANCE, 0x80)
    add(marker.POOL, marker.LIMIT - marker.POOL)
    add(english.KEY_TABLE, 240 * 4)
    for r in json.loads((build.ROOT / "script/exe.json").read_text(encoding="utf-8")):
        if not r["en"]:
            continue
        add(int(r["id"][1:], 16), r["max"] + 1)
        for ref in r["ptr"]:
            add(int(ref, 16), 4)
        for ref in r["lui"]:
            add(int(ref, 16), 2)
            add(int(ref, 16) + 4, 2)
    return allowed


def entries(path):
    return [bdp.decompress(e) if e.startswith(bdp.F1) else e for e in bdp.unpack(path.read_bytes())]


def compare(old, new, tmp):
    """Problems, as text, in the built tree against the original one."""
    problems = []
    gfx_entries = {}
    for files, _ in ROWS.values():
        for file, entry in files:
            gfx_entries.setdefault(file, set()).add(entry)
    for file, entry in RECORDS:
        gfx_entries.setdefault(file, set()).add(entry)
    messages = {f"EVENT/MESS0{n}.BDP": n for n in range(1, 5)}
    names = {p.relative_to(old).as_posix() for p in old.rglob("*") if p.is_file()}
    built = {p.relative_to(new).as_posix() for p in new.rglob("*") if p.is_file()}
    problems += [f"file set differs: {n}" for n in sorted(names ^ built)]
    for name in sorted(names & built):
        a, b = (old / name).read_bytes(), (new / name).read_bytes()
        if a == b:
            continue
        if name == EXE:
            if len(a) != len(b):
                problems.append(f"{name}: size changed")
                continue
            allowed = exe_allowed(tmp, len(a))
            bad = [i for i in range(len(a)) if a[i] != b[i] and i not in allowed]
            if bad:
                problems.append(f"{name}: {len(bad)} bytes written outside the allowed ranges, first at {bad[0]:#x}")
        elif name in messages:
            (x,), (y,) = entries(old / name), entries(new / name)
            x, y = x.split(b"\r\n"), y.split(b"\r\n")
            rows = json.loads((build.ROOT / f"script/MESS0{messages[name]}.json").read_text(encoding="utf-8"))
            intended = {2 + r["slot"] for r in rows if r["en"]}
            if len(x) != len(y):
                problems.append(f"{name}: line count changed")
            elif bad := [i for i in range(len(x)) if x[i] != y[i] and i not in intended]:
                problems.append(f"{name}: lines without English changed: {bad[:5]}")
        elif name in gfx_entries:
            x, y = entries(old / name), entries(new / name)
            bad = [i for i in range(min(len(x), len(y))) if x[i] != y[i] and i not in gfx_entries[name]]
            if len(x) != len(y) or bad:
                problems.append(f"{name}: entries changed that no redraw names: {bad}")
        else:
            problems.append(f"{name}: changed, but no insert step writes it")
    return problems


def audio_problems(image):
    """Tracks 2 to 5 follow the data track in the single BIN, byte for byte."""
    tracks = [build.CUE.parent / f"{build.DISC} (Track {n}).bin" for n in range(2, 6)]
    with image.open("rb") as built:
        built.seek(-sum(t.stat().st_size for t in tracks), 2)
        return [f"audio track {n} differs" for n, t in enumerate(tracks, 2) if built.read(t.stat().st_size) != t.read_bytes()]


def main():
    open_lines = len(re.findall(r"^- \[ \]", (build.ROOT / "docs/polish.md").read_text(encoding="utf-8"), re.M))
    problems = [f"docs/polish.md: {open_lines} lines not ticked"] if open_lines else []
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        original, stage = tmp / "original", tmp / "stage"
        original.mkdir()
        stage.mkdir()
        build.unpack(original)
        cue = tmp / "out/english.cue"
        subprocess.run([sys.executable, "-X", "utf8", "tools/build.py", "--out", cue], cwd=build.ROOT, check=True,
                       stdout=subprocess.DEVNULL)
        build.run_iso("dumpsxiso", stage, "-x", "tree", "-s", "layout.xml", cue)
        problems += compare(original / "tree", stage / "tree", tmp)
        problems += audio_problems(cue.with_suffix(".bin"))
    for p in problems:
        print(p)
    print(f"check_build: {len(problems)} problems" if problems else "check_build: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
