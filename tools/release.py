"""Build, gate and package one release (the skill's references/pipeline.md §Release). Never publishes.

    python -X utf8 tools/release.py --version 1.0 [--force] [--skip-tour]

Stops at the first failure: build, tests, smoke, jp_left, qa_gate on every work/qa/**/manifest.tsv, 4 page
screenshots committed in docs/screenshots/, textcover, boxes, docs/polish.md and docs/bugs.md all ticked,
README.md and zip README filled in, debug off, Track 1 extraction, xdelta3 patch, re-apply to a clean original
(plus multi-track CUE smoke boot), patchaudit (no original data in the patch), zip (patch + README.md).
Based on the skill's assets/release.py.
"""
import argparse, filecmp, glob, hashlib, json, os, re, shutil, subprocess, sys, tempfile, zipfile, zlib
from pathlib import Path
from struct import unpack_from

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]

# ---- CONFIG: this game's files and commands (paths from the repo root) ----
GAME = "m_kimi_o_tsutaete_en"
ORIGINAL = "rom/m [emu] - Kimi o Tsutaete (Japan) (Track 1).bin"  # pinned in rom.sha1; Tracks 2-5 are untouched CD-DA
BUILT = "build/m_kimi_o_tsutaete_en.bin"                          # playable combined 5-track BIN kept in build/
BUILT_TRACK1 = "build/m_kimi_o_tsutaete_en_track1.bin"            # exact Track 1 slice of BUILT, patched by xdelta3
ZIP_README = "docs/release_readme.md"                             # stored as README.md in the zip
XDELTA = "xdelta3"                                                # finds tools/xdelta3/xdelta3-<version>.exe
MAX_CARRY_MB = 16
STEPS = {
    "build": PY + ["tools/build.py"],
    "tests": PY + ["tools/check.py"],
    "smoke": PY + ["{scripts}/emu.py", "build/m_kimi_o_tsutaete_en.cue", "--out", "work/qa/release-smoke",
                   "--route", "tools/routes/boot.txt", "--smoke"],
    "jp_left": PY + ["tools/release.py", "--check", "jp_left"],
    "textcover": PY + ["{scripts}/textcover.py", "work/qa/tour_run", "build/strings.tsv",
                       "--waive", "docs/text_unshown.tsv"],
    "boxes": PY + ["tools/release.py", "--check", "boxes"],
    "nullread": [],
    "melonds": [],
    "debug_off": PY + ["tools/release.py", "--check", "debug_off"],
    "finalize": PY + ["tools/release.py", "--check", "extract_track1"],
}
# ---- end of CONFIG ----


def images():
    """[(original, built_for_tour)] used for tour/build verification."""
    orig, built = ([x] if isinstance(x, str) else list(x) for x in (ORIGINAL, BUILT))
    if len(orig) != len(built) or any(Path(p).suffix.lower() == ".cue" for p in orig + built):
        sys.exit("CONFIG: ORIGINAL and BUILT need one image per disc, in the same order (the .bin, never the .cue)")
    return list(zip(orig, built))


def patch_images():
    """[(original_track1, built_track1)]: Track 1 only; Tracks 2-5 are untouched CD-DA audio."""
    return [(ORIGINAL, BUILT_TRACK1)]


def sums(path):
    """(size, CRC32, SHA-1) read in chunks: disc images are large."""
    crc, sha = 0, hashlib.sha1()
    with open(ROOT / path, "rb") as f:
        while chunk := f.read(1 << 24):
            crc, _ = zlib.crc32(chunk, crc), sha.update(chunk)
    return (ROOT / path).stat().st_size, f"{crc:08X}", sha.hexdigest()


def run(name, scripts):
    cmd = STEPS.get(name)
    if cmd is None:
        return f"STEPS[{name!r}] is not filled in: set its command, or [] if this game has none"
    if not cmd:
        print(f"-- {name}: none for this game")
        return None
    r = subprocess.run([str(c).replace("{scripts}", scripts) for c in cmd], cwd=ROOT)
    return r.returncode and f"exit {r.returncode}"


def tour(scripts):
    mans = sorted(glob.glob(str(ROOT / "work/qa/**/manifest.tsv"), recursive=True))  # manifest.tsv.retired is skipped
    if not mans:
        return "no work/qa/**/manifest.tsv: run the visual tour and story pass first"
    story = ROOT / "work/qa/story/manifest.tsv"
    if story.exists() and (ROOT / "tools/batches.py").exists():
        for cmd in (PY + ["tools/batches.py", "chapters"],
                    PY + [f"{scripts}/qa_gate.py", "init", str(story), "work/qa/story/chapters", "--glob", "*.txt"]):
            if subprocess.run(cmd, cwd=ROOT).returncode:
                return f"regenerating the story pass parts failed: {' '.join(map(str, cmd[3:5]))}"
    for m in mans:
        rec = Path(m + ".build")
        named = rec.exists() and (Path(m).parent / rec.read_text(encoding="utf-8").rstrip("\n").split("\t", 1)[-1]).resolve()
        ok = {p for _, b in images() for p in ((ROOT / b).resolve(), (ROOT / b).resolve().with_suffix(".cue"))}
        if named and named not in ok:
            return f"{os.path.relpath(rec, ROOT)} names {named.name}, not {BUILT}: re-run qa_gate.py init --build <BUILT>"
        if subprocess.run(PY + [f"{scripts}/qa_gate.py", "check", m, str(Path(m).parent / "verdicts")], cwd=ROOT).returncode:
            return f"qa_gate.py check fails on {os.path.relpath(m, ROOT)}"


def pages(scripts):
    sys.path.insert(0, os.path.join(scripts, "hooks"))
    from guard_bash import page_shots
    return page_shots(ROOT)


def polish(_):
    for name in ("docs/polish.md", "docs/bugs.md"):
        p = ROOT / name
        left = re.findall(r"(?m)^\s*[-*]\s*\[ \].*$", p.read_text(encoding="utf-8")) if p.exists() else []
        if left:
            return f"{len(left)} unticked in {name}, first: {left[0].strip()}"


def readme(scripts):
    sys.path.insert(0, os.path.join(scripts, "hooks"))
    from guard_bash import PLACEHOLDER
    for name in {"README.md", ZIP_README}:
        if not (ROOT / name).exists():
            return f"no {name}"
        left = sorted(set(PLACEHOLDER.findall((ROOT / name).read_text(encoding="utf-8"))))
        if left:
            return f"{name} still has template placeholders: {' '.join(f'<{x}>' for x in left[:8])}"


def patch_kind(orig, built):
    orig, built = ROOT / orig, ROOT / built
    big = max(orig.stat().st_size, built.stat().st_size) > 16 << 20
    return "xdelta" if orig.suffix.lower() in (".iso", ".bin", ".img", ".cso", ".nds") or big else "bps"


def xdelta():
    local = [ROOT / XDELTA] + sorted((ROOT / "tools/xdelta3").glob("xdelta3*"))
    exe = next((str(p) for p in local if p.is_file()), None) or shutil.which(XDELTA)
    if not exe:
        sys.exit(f"release stopped at patch: no {XDELTA}: run fetch_emu.py xdelta3, or set XDELTA")
    return exe


def make_patch(scripts, orig, built, out):
    pins = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if (ROOT / "rom.sha1").exists() else []
    want = {l.split()[0].lower() for l in pins if l.strip() and not l.startswith("#")}
    if want and sums(orig)[2] not in want:
        return f"{orig} is not a dump rom.sha1 pins"
    orig, built = ROOT / orig, ROOT / built
    size = max(orig.stat().st_size, 1 << 20)
    cmd = [xdelta(), "-f", "-e", "-9", "-A=", "-B", str(size), "-W", str(min(size, 1 << 26)), "-I", "0",
           *(["-C", "16,8,4,128,16,64,128"] if size > 400 << 20 else []), "-s", str(orig), str(built), str(out)]
    return subprocess.run(cmd, cwd=ROOT).returncode and "patch tool failed"


def reapply(scripts, orig, built, patch):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        clean = tmp / "clean.bin"
        out = tmp / Path(orig).name
        shutil.copy(ROOT / orig, clean)
        cmd = [xdelta(), "-f", "-d", "-B", str(max(clean.stat().st_size, 1 << 20)), "-s", str(clean), str(patch), str(out)]
        if subprocess.run(cmd, cwd=ROOT).returncode:
            return "applying the patch failed"
        if not filecmp.cmp(out, ROOT / built, shallow=False):
            return "the patch applied to a clean original does not reproduce Track 1"
        # Prove the patched Track 1 boots cleanly with the original multi-track .cue and untouched Tracks 2-5.
        rom_dir = (ROOT / "rom").resolve()
        cue_lines = []
        for line in (rom_dir / "m [emu] - Kimi o Tsutaete (Japan).cue").read_text(encoding="utf-8").splitlines():
            if "(Track 1).bin" in line:
                cue_lines.append(line)
            elif 'FILE "' in line:
                name = line.split('"', 2)[1]
                cue_lines.append(line.replace(f'"{name}"', f'"{(rom_dir / name).as_posix()}"'))
            else:
                cue_lines.append(line)
        cue = tmp / "reapplied.cue"
        cue.write_text("\n".join(cue_lines) + "\n", encoding="utf-8")
        smoke = subprocess.run(PY + [f"{scripts}/emu.py", str(cue), "--out", str(tmp / "smoke"),
                                     "--route", str(ROOT / "tools/routes/boot.txt"), "--smoke"], cwd=ROOT)
        if smoke.returncode:
            return "smoke boot of the re-applied Track 1 + original multi-track CUE failed"


def audit(scripts, orig, built, patch):
    cmd = PY + [f"{scripts}/patchaudit.py", str(ROOT / orig), str(patch), "--built", str(ROOT / built),
                "--max-carry", str(MAX_CARRY_MB), "--xdelta", xdelta()]
    return subprocess.run(cmd, cwd=ROOT).returncode and "the patch carries original data (patchaudit.py above)"


def make_zip(patches, zpath, version):
    def ids(i):
        pairs = patch_images()
        return "\n".join("{:,} bytes, CRC32 {}, SHA-1 {}".format(*sums(p[i])) for p in pairs)
    text = (ROOT / ZIP_README).read_text(encoding="utf-8")
    text = text.replace("{VERSION}", version).replace("{BASE}", ids(0)).replace("{PATCHED}", ids(1))
    if left := sorted(set(re.findall(r"\{[A-Z][A-Z0-9_]*\}|@[A-Z][A-Z0-9_]*@", text))):
        sys.exit(f"release stopped at zip: {ZIP_README} has {' '.join(left)}; only {{VERSION}} {{BASE}} {{PATCHED}} are filled")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_STORED) as z:
        for patch in patches:
            z.write(patch, patch.name)
        z.writestr("README.md", text)
    print(f"{zpath.relative_to(ROOT).as_posix()}: {' + '.join(p.name for p in patches)} + README.md")


# ---- Project-specific check helpers ----

def check_jp_left(scripts):
    sys.path.insert(0, str(ROOT / "tools"))
    import bdp, build, check_build, extract
    keep = {line.split()[0] for line in (ROOT / "script/keep_jp.txt").read_text(encoding="utf-8").splitlines()
            if line and not line.startswith("#")}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        build.run_iso("dumpsxiso", tmp, "-x", "tree", "-s", "layout.xml", build.OUTPUT)
        tree = tmp / "tree"
        # 1. All non-data message lines across MESS01..04 through jp_left.py --sjis --kanji-runs --min 2
        for n in range(1, 5):
            bank = f"MESS0{n}"
            data_slots = {r["slot"] for r in json.loads((ROOT / f"script/{bank}.json").read_text(encoding="utf-8"))
                          if r.get("status") == "data"}
            lines = bdp.unpack((tree / f"EVENT/{bank}.BDP").read_bytes())[0].split(b"\r\n")
            live = bytearray()
            for idx, line in enumerate(lines[2:]):
                if idx not in data_slots:
                    # Drop the intentional stacked middle dot (81 45) used for "time passes"
                    live += line.replace(b"\x81\x45", b".") + b"\x00"
            f = tmp / f"{bank}_live.bin"
            f.write_bytes(live)
            r = subprocess.run(PY + [f"{scripts}/jp_left.py", str(f), "--sjis", "--kanji-runs", "--min", "2"], cwd=ROOT)
            if r.returncode:
                return f"jp_left.py found Japanese in live lines of {bank}"
        # 2. All reachable EXE strings through jp_left.py --sjis --kanji-runs --min 2 --slots --known
        exe_path = tree / check_build.EXE
        exe = exe_path.read_bytes()
        refs = {unpack_from("<I", exe, extract.file_offset(at))[0]: at
                for table in check_build.TABLES for at in table}
        refs |= dict(extract.literal_refs(exe))
        slots, known = [], []
        for address, source in sorted(refs.items()):
            if not any(address in area for area in check_build.STRINGS):
                continue
            off = extract.file_offset(address)
            text = exe[off:exe.index(0, off)].decode("cp932", "replace")
            if text and min(text) < " ":
                continue
            slots.append(f"{extract.file_offset(source):X} {off:X}\n")
            if f"e{address:08X}" in keep:
                known.append(f"{off:X} e{address:08X} in script/keep_jp.txt\n")
        # Font lookup table 0x80093A68 (docs/re/exe-and-code.md): sorted (u16 sjis, s16 half_idx) entries, not text.
        known.append(f"{extract.file_offset(0x80093C18):X} font half-width lookup table 0x80093A68 (docs/re/exe-and-code.md)\n")
        slots_file, known_file = tmp / "exe_slots.txt", tmp / "exe_known.txt"
        slots_file.write_text("".join(slots), encoding="utf-8")
        known_file.write_text("".join(known), encoding="utf-8")
        r = subprocess.run(PY + [f"{scripts}/jp_left.py", str(exe_path), "--sjis", "--dbcs", "--kanji-runs", "--min", "2",
                                 "--slots", str(slots_file), "--known", str(known_file)], cwd=ROOT)
        if r.returncode:
            return "jp_left.py found unexpected Japanese in SLPS_003.93"
    print("jp_left: 0 unexpected Japanese runs in MESS01..04 and SLPS_003.93")
    return None


def check_boxes(scripts):
    sys.path.insert(0, str(ROOT / "tools"))
    import widths
    with tempfile.TemporaryDirectory() as tmp:
        text, boxes = widths.export_english(Path(tmp))
        r = subprocess.run(PY + [f"{scripts}/boxes.py", str(text), str(boxes)], cwd=ROOT)
        if r.returncode:
            return "boxes.py failed on English export"
    return None


def check_debug_off(_):
    import ast
    sys.path.insert(0, str(ROOT / "tools"))
    import bdp, build, check_build
    for src in ("tools/build.py", "tools/english.py"):
        tree = ast.parse((ROOT / src).read_text(encoding="utf-8"), filename=src)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) and any("debug" in a.name for a in node.names):
                return f"{src} imports debug module"
            if isinstance(node, ast.ImportFrom) and node.module and "debug" in node.module:
                return f"{src} imports from {node.module}"
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        build.run_iso("dumpsxiso", tmp, "-x", "tree", "-s", "layout.xml", build.OUTPUT)
        exe = (tmp / "tree" / check_build.EXE).read_bytes()
        for needle in (b"QUICK BROWN", b"[m1_", b"WallaceW"):
            if needle in exe:
                return f"marker/debug token {needle!r} found in {check_build.EXE}"
        for n in range(1, 5):
            m = bdp.unpack((tmp / f"tree/EVENT/MESS0{n}.BDP").read_bytes())[0]
            if b"[m1_" in m or b"QUICK BROWN" in m:
                return f"marker text found in EVENT/MESS0{n}.BDP"
    print("debug_off: ok (no debug hooks or marker text in built disc)")
    return None


def extract_track1(_):
    sys.path.insert(0, str(ROOT / "tools"))
    import build
    tracks25 = [build.CUE.parent / f"{build.DISC} (Track {n}).bin" for n in range(2, 6)]
    audio_len = sum(t.stat().st_size for t in tracks25)
    combined = ROOT / BUILT
    t1_len = combined.stat().st_size - audio_len
    if t1_len <= 0 or t1_len % 2352 != 0:
        return f"unexpected Track 1 size {t1_len} in {BUILT}"
    out = ROOT / BUILT_TRACK1
    with combined.open("rb") as src, out.open("wb") as dst:
        rem = t1_len
        while rem > 0:
            chunk = src.read(min(rem, 1 << 20))
            dst.write(chunk)
            rem -= len(chunk)
        for n, t in enumerate(tracks25, 2):
            if src.read(t.stat().st_size) != t.read_bytes():
                return f"audio track {n} in {BUILT} does not match original"
        if src.read(1):
            return f"unexpected trailing bytes in {BUILT}"
    print(f"extract_track1: {BUILT_TRACK1} ({t1_len:,} bytes, {t1_len // 2352} sectors; Tracks 2-5 byte-identical)")
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", help="X.Y, used in the file names")
    ap.add_argument("--force", action="store_true", help="overwrite this version's existing release files")
    ap.add_argument("--skip-tour", action="store_true", help="skip qa_gate and page_shots (iteration only: not a release)")
    ap.add_argument("--check", choices=("jp_left", "boxes", "debug_off", "extract_track1"),
                    help="run one internal release check helper")
    a = ap.parse_args(argv)
    sys.path.insert(0, str(ROOT / "tools"))
    from skill import SCRIPTS
    scripts = SCRIPTS.replace("\\", "/")

    if a.check:
        fn = {"jp_left": check_jp_left, "boxes": check_boxes, "debug_off": check_debug_off,
              "extract_track1": extract_track1}[a.check]
        err = fn(scripts)
        if err:
            sys.exit(err)
        return

    if not a.version:
        ap.error("--version is required")
    out_dir = ROOT / "release"
    stem = f"{GAME}_v{a.version}"
    existing = [p for x in ("bps", "xdelta", "zip") for p in out_dir.glob(f"{stem}*.{x}")]
    if existing and not a.force:
        sys.exit(f"{', '.join(p.name for p in existing)} already exist: pick a new --version, or --force to overwrite")

    chain = [(n, lambda s, n=n: run(n, s)) for n in ("build", "tests", "smoke", "jp_left")]
    chain += [("qa_gate", tour), ("page_shots", pages)] if not a.skip_tour else []
    chain += [(n, lambda s, n=n: run(n, s)) for n in ("textcover", "boxes")]
    chain += [("polish", polish), ("readme", readme), ("debug_off", lambda s: run("debug_off", s)),
              ("finalize", lambda s: run("finalize", s))]
    for name, step in chain:
        print(f"== {name}", flush=True)
        err = step(scripts)
        if err:
            sys.exit(f"release stopped at {name}: {err}")

    out_dir.mkdir(exist_ok=True)
    pairs, patches = patch_images(), []
    for n, (orig, built) in enumerate(pairs, 1):
        patch = out_dir / f"{stem}{f'_Disc{n}' if len(pairs) > 1 else ''}.{patch_kind(orig, built)}"
        for name, step in [("patch", lambda: make_patch(scripts, orig, built, patch)),
                           ("re-apply", lambda: reapply(scripts, orig, built, patch)),
                           ("audit", lambda: audit(scripts, orig, built, patch))]:
            print(f"== {name} {built}", flush=True)
            err = step()
            if err:
                sys.exit(f"release stopped at {name}: {err}")
        patches.append(patch)
    make_zip(patches, out_dir / f"{stem}.zip", a.version)
    if a.skip_tour:
        print("--skip-tour: the QA and page screenshot gates did not run, so this is not a release to ship")


if __name__ == "__main__":
    main()
