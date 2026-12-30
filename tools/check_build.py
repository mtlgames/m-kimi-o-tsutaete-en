"""Phase 7 check on the English disc: build it, unpack it again and compare it with the original and the script.

- Read back: every translated message and EXE string is on the disc (following each pointer and lui pair), every
  keyboard key, redrawn texture and moved sprite list is the expected one, and each table has its expected count.
- No Japanese string is left where the EXE's pointers or code can reach it, except those script/keep_jp.txt explains.
- Writes: the EXE differs from the original only inside the declared ranges (hooks, font, advance table, text
  slots, pointers, keyboard, relocation pool), and exactly by the ordered writes of the patch steps
  (tools/romdiff.py: original bytes, final bytes, no two writes overlapping). The .asm hooks sit only on the sites
  of tools/exe_sites.tsv, and no original branch or pointer lands inside a replaced site.
- Nothing else changed: no file, archive entry or audio track.
- Every English string fits the box it is drawn in (skill boxes.py), and docs/polish.md is fully ticked.

    python -X utf8 tools/check_build.py
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from struct import unpack_from
from tempfile import TemporaryDirectory

import bdp
import build
import english
import extract
import gfx
import layout
import marker
import widths
from gfx_rows import RECORDS, ROWS
from skill import SCRIPTS

EXE = "SLPS_003.93"
SECTOR = 2352
SITES = build.ROOT / "tools/exe_sites.tsv"
CODE = range(0x80014D2C, 0x80068468, 4)
FREE = range(0x80093000, 0x80094000)  # hook bodies and the advance table, in unused kanji of the font
# (address, bytes) of each hook body's .area in the .asm files, and of the advance table.
BODIES = ((0x80093000, 0x100), (0x80093100, 0x100), (layout.ADVANCE, 0x80), (0x80093300, 0x200), (0x80093500, 0x100))
# What a complete English disc holds. A translation or a redraw added or dropped on purpose changes a number here.
COUNTS = {"MESS01": 1332, "MESS02": 1290, "MESS03": 1312, "MESS04": 1290, "EXE strings": 189,
          "EXE references": 196, "keys": 240, "textures": 17, "sprite lists": 2}


def script(name):
    return json.loads((build.ROOT / f"script/{name}.json").read_text(encoding="utf-8"))


def entries(path):
    return [bdp.decompress(e) if e.startswith(bdp.F1) else e for e in bdp.unpack(path.read_bytes())]


def offset(address):
    return extract.file_offset(address)


def readback(old, new):
    """(problems, counts): what the script and the redraws say must be in the built tree, read from its files."""
    problems, counts = [], {}
    for n in range(1, 5):
        bank = f"MESS0{n}"
        name = f"EVENT/{bank}.BDP"
        (x,), (y,) = entries(old / name), entries(new / name)
        want, got = x.split(b"\r\n"), y.split(b"\r\n")
        rows = [r for r in script(bank) if r["en"]]
        for r in rows:
            want[2 + r["slot"]] = english.encode_message(r["en"], r["box"])
        counts[bank] = len(rows)
        if len(want) != len(got):
            problems.append(f"{name}: {len(got)} lines, expected {len(want)}")
        elif bad := [i - 2 for i in range(len(want)) if want[i] != got[i]]:
            problems.append(f"{name}: {len(bad)} messages are not the expected ones, first slots {bad[:5]}")

    exe = (new / EXE).read_bytes()

    def holds(address, raw):
        return address is not None and 0 <= offset(address) < len(exe) and exe.startswith(raw + b"\0", offset(address))

    literals = {pc: address for address, pc in extract.literal_refs(exe)}
    rows = [r for r in script("exe") if r["en"]]
    counts["EXE strings"], counts["EXE references"] = len(rows), 0
    for r in rows:
        raw = english.exe_bytes(r)
        refs = [(p, unpack_from("<I", exe, offset(int(p, 16)))[0]) for p in r["ptr"]]
        refs += [(p, literals.get(int(p, 16))) for p in r["lui"]]
        counts["EXE references"] += len(refs)
        bad = [f"{p} -> {'no lui pair' if a is None else f'{a:08X}'}" for p, a in refs if not holds(a, raw)]
        if bad or not refs:
            problems.append(f"{EXE}: {r['id']} {r['en']!r} is not behind {bad or 'any reference'}")

    keys = bytearray((old / EXE).read_bytes())
    english.keyboard(keys, marker.POOL)
    counts["keys"] = 240
    for i in range(240):
        at = offset(english.KEY_TABLE) + 4 * i
        want = offset(unpack_from("<I", keys, at)[0])
        if not holds(unpack_from("<I", exe, at)[0], bytes(keys[want:keys.index(0, want)])):
            problems.append(f"{EXE}: keyboard key {i} is not the expected one")

    counts["textures"] = 0
    for file, redrawn in gfx.redraw(old).items():
        got = entries(new / file)
        for entry, (name, _, image, _) in redrawn.items():
            counts["textures"] += 1
            if got[entry] != image.bytes():
                problems.append(f"{file}[{entry}]: not the redrawn texture {name}")
    counts["sprite lists"] = len(RECORDS)
    for (file, entry), edits in RECORDS.items():
        want = bytearray(entries(old / file)[entry])
        for at, _, after in edits:
            want[at:at + len(after) // 2] = bytes.fromhex(after)
        if entries(new / file)[entry] != want:
            problems.append(f"{file}[{entry}]: sprite list is not the edited one")

    problems += [f"{table}: {counts.get(table)} read back, expected {COUNTS[table]}"
                 for table in COUNTS if counts.get(table) != COUNTS[table]]
    return problems, counts


JAPANESE = re.compile("[\u3040-\u30ff\u3400-\u9fff]|[\uff66-\uff9f]{3}")
STRINGS = (range(0x80010000, 0x80013680), range(0x8006CF74, 0x8006CFB4), range(0x800AD8A8, 0x800AE064),
           range(marker.POOL, marker.LIMIT))
TABLES = (range(0x8006846C, 0x8006DE24, 4), range(0x800AD8A8, 0x800AE064, 4))  # the game's pointer words


def japanese_problems(exe):
    """Japanese the game can still reach. Not by the extractor's list: every pointer word of the data sections and every
    address the code builds is followed. (Unreferenced originals stay behind where a string moved to the pool.)"""
    keep = {line.split()[0] for line in (build.ROOT / "script/keep_jp.txt").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")}
    refs = {unpack_from("<I", exe, offset(at))[0]: at for table in TABLES for at in table}
    refs |= dict(extract.literal_refs(exe))
    found, reached = [], 0
    for address, source in sorted(refs.items()):
        if not any(address in area for area in STRINGS):
            continue
        text = exe[offset(address):exe.index(0, offset(address))].decode("cp932", "replace")
        if text and min(text) < " ":
            continue  # a jump table: the game's text holds no control bytes
        reached += 1
        if JAPANESE.search(text) and f"e{address:08X}" not in keep:
            found.append(f"{EXE}: Japanese at {address:08X}, reached from {source:08X}: {text!r}")
    if reached < 400:  # 477 today: the walk itself must not silently come up empty
        found.append(f"{EXE}: the scan for Japanese followed only {reached} strings")
    return found


def sites():
    out = {}
    for line in SITES.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            address, original, name = line.split("\t")
            out[int(address, 16)] = (bytes.fromhex(original), name)
    return out


def site_problems(exe):
    """The hooks against tools/exe_sites.tsv, and nothing of the original landing inside one of them."""
    listed, problems, written = sites(), [], {}
    font = range(offset(layout.FONT), offset(layout.FONT) + 94 * 11)
    for asm in english.ASM:
        for a, b in english.runs(english.asm_written(asm, len(exe))):
            address = a - 0x800 + extract.BASE
            if a not in font and address not in FREE:
                written[address] = (exe[a:b], asm.name)
    for address in sorted(written.keys() | listed.keys()):
        if written.get(address) != listed.get(address):
            found, want = (f"{v[0].hex()} {v[1]}" if v else "nothing" for v in (written.get(address), listed.get(address)))
            problems.append(f"hook site {address:08X}: patch and original give {found}, exe_sites.tsv has {want}")

    # A target may be a site's first word (the hook then runs, as for the code before it), never a later one.
    inner = {a: s for s, (raw, _) in listed.items() for a in range(s + 1, s + len(raw))}
    for pc in CODE:
        if pc in inner or pc in listed:
            continue
        word, = unpack_from("<I", exe, offset(pc))
        op = word >> 26
        if op in (2, 3):
            target = (pc & 0xF0000000) | (word & 0x3FFFFFF) << 2
        elif op in (1, 4, 5, 6, 7) or (op in (16, 17, 18) and word >> 21 & 31 == 8):
            target = pc + 4 + (((word & 0xFFFF) ^ 0x8000) - 0x8000) * 4
        else:
            continue
        if target in inner:
            problems.append(f"branch at {pc:08X} lands at {target:08X}, inside the hook at {inner[target]:08X}")
    for at in range(0x800, len(exe) - 3, 4):  # jump tables and function pointers
        word, = unpack_from("<I", exe, at)
        if word in inner and word in CODE:
            problems.append(f"pointer at {at - 0x800 + extract.BASE:08X} into the hook at {inner[word]:08X}")
    return problems


def allowed_ranges():
    """[(start, end)] EXE offsets a patch may change, from declarations only: nothing here runs the patcher."""
    spans = [(offset(a), len(raw)) for a, (raw, _) in sites().items()]
    spans += [(offset(a), size) for a, size in BODIES]
    spans += [(offset(layout.FONT), 94 * 11), (offset(english.KEY_TABLE), 240 * 4),
              (offset(marker.POOL), marker.LIMIT - marker.POOL)]
    for r in script("exe"):
        if r["en"]:
            spans.append((offset(int(r["id"][1:], 16)), r["max"] + 1))  # the string's own slot and its end byte
            spans += [(offset(int(p, 16)), 4) for p in r["ptr"]]
            spans += [(offset(int(p, 16)) + at, 2) for p in r["lui"] for at in (0, 4)]  # the two immediates
    return [(start, start + size) for start, size in spans]


def romdiff(label, *args):
    run = subprocess.run([sys.executable, "-X", "utf8", build.ROOT / "tools/romdiff.py", *args],
                         capture_output=True, encoding="utf-8")
    return [f"{EXE} {label}: {line}" for line in (run.stdout + run.stderr).strip().splitlines()[-20:]] if run.returncode else []


def range_problems(original, built):
    """The built EXE differs from the original only inside the declared ranges, whatever the patcher did."""
    return romdiff("ranges", original, built, *(f"{a:X}-{b - 1:X}" for a, b in allowed_ranges()))


def write_problems(original, built, tmp):
    """Replay the patch steps on a copy of the original EXE, then hold the built EXE to that ledger."""
    ledger = tmp / "ledger"
    ledger.mkdir(exist_ok=True)
    shutil.copy(original, ledger / EXE)
    writes = []
    english.patch_exe(ledger, writes=writes)
    log = tmp / "writes.txt"
    log.write_text("".join(f"{a:X} {before.hex()} {after.hex()} {writer}\n" for a, before, after, writer in writes),
                   encoding="utf-8", newline="\n")
    return romdiff("writes", original, built, "--writes", log)


def compare(old, new):
    """Problems, as text, with what changed: only the EXE, the message banks and the redrawn entries may."""
    problems = []
    gfx_entries = {}
    for files, _ in ROWS.values():
        for file, entry in files:
            gfx_entries.setdefault(file, set()).add(entry)
    for file, entry in RECORDS:
        gfx_entries.setdefault(file, set()).add(entry)
    messages = {f"EVENT/MESS0{n}.BDP" for n in range(1, 5)}
    names = {p.relative_to(old).as_posix() for p in old.rglob("*") if p.is_file()}
    built = {p.relative_to(new).as_posix() for p in new.rglob("*") if p.is_file()}
    problems += [f"file set differs: {n}" for n in sorted(names ^ built)]
    for name in sorted(names & built):
        a, b = (old / name).read_bytes(), (new / name).read_bytes()
        if a == b or name in messages:  # messages: readback() holds every line
            continue
        if name == EXE:  # which bytes: range_problems() and write_problems()
            if len(a) != len(b):
                problems.append(f"{name}: size changed")
        elif name in gfx_entries:
            x, y = entries(old / name), entries(new / name)
            bad = [i for i in range(min(len(x), len(y))) if x[i] != y[i] and i not in gfx_entries[name]]
            if len(x) != len(y) or bad:
                problems.append(f"{name}: entries changed that no redraw names: {bad}")
        else:
            problems.append(f"{name}: changed, but no insert step writes it")
    return problems


def box_problems(tmp):
    """The English strings as drawn, through the skill's box gate: every group has a measured box with its shot."""
    try:
        text, boxes = widths.export_english(tmp)
    except ValueError as e:
        return [str(e)]
    run = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "boxes.py"), text, boxes],
                         cwd=build.ROOT, capture_output=True, encoding="utf-8")
    if not run.returncode:
        return []
    return [f"boxes: {line}" for line in (run.stdout + run.stderr).strip().splitlines()] + [
        "boxes: the shots come from tools/check_marker.py"]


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
        old, new = original / "tree", stage / "tree"
        problems += compare(old, new)
        found, counts = readback(old, new)
        problems += found
        problems += japanese_problems((new / EXE).read_bytes())
        problems += site_problems((old / EXE).read_bytes())
        problems += range_problems(old / EXE, new / EXE)
        problems += write_problems(old / EXE, new / EXE, tmp)
        problems += box_problems(tmp)
        problems += audio_problems(cue.with_suffix(".bin"))
    print("read back: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    for p in problems:
        print(p)
    print(f"check_build: {len(problems)} problems" if problems else "check_build: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
