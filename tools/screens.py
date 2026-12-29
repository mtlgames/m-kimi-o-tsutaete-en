"""Phase 8 tour of the menu screens: every row of tools/debug/screens.tsv from a cold boot, with shots and logged strings.

    python -X utf8 tools/screens.py run [NAME ..]        the built disc, into work/qa/tour_run/screens/<name>/
    python -X utf8 tools/screens.py run --jp [NAME ..]   the same buttons on the original disc (work/qa/tour_run_jp/screens/)
    python -X utf8 tools/screens.py sheets [--jp]        full-screen contact sheets by group (work/qa/tour_en/, tour_jp/)

A row is skipped while the disc, the scripts and the row are unchanged. Exit 1 if a run fails.
"""
import argparse
import hashlib
import re
import sys
from pathlib import Path

import build
import tour
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool  # noqa: E402

ROOT = build.ROOT
LIST, HOOKS = ROOT / "tools/debug/screens.tsv", ROOT / "tools/debug/screens.lua"
SCRIPT = [tour.WARP, tour.TOUR, HOOKS]
PER_SHEET = 6


def rows():
    out = {}
    for line in LIST.read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            name, group, discs, scene, variables, steps = line.split("\t")
            out[name] = (group, discs, scene, [v.strip() for v in variables.split("; ") if v.strip()], steps)
    return out


def script(steps):
    """(the STEPS table of screens.lua, its length in frames, its number of shots)"""
    while re.search(r"\d+\[[^\[\]]*\]", steps):
        steps = re.sub(r"(\d+)\[([^\[\]]*)\]", lambda m: " ".join([m[2]] * int(m[1])), steps)
    steps = steps.split()
    frames = sum(int(s) if s.isdigit() else 0 if s == "*" else 44 for s in steps)
    return "{" + ",".join(s if s.isdigit() else f"'{s}'" for s in steps) + "}", frames, steps.count("*")


def folder(japanese):
    return (tour.RUN.with_name("tour_run_jp") if japanese else tour.RUN) / "screens"


def key(row, japanese, disc):
    h = hashlib.sha256(repr(row).encode() + disc)
    for path in SCRIPT:
        h.update(path.read_bytes())
    return h.hexdigest()


def play(name, row, japanese):
    _, _, scene, variables, steps = row
    out = folder(japanese) / name
    if out.is_dir():
        for old in out.glob("*.png"):
            old.unlink()
    out.mkdir(parents=True, exist_ok=True)
    table, frames, shots = script(steps)
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(build.CUE if japanese else build.OUTPUT),
           "--out", str(out), "--debugger", "--frames", str(frames + 200), "--timeout", "1500", "--stall", "600",
           "--var", f"NAME='{name}'", "--var", f"STEPS={table}"]
    for path in SCRIPT:
        cmd += ["--script", str(path)]
    for variable in ([f"SCENE='{scene}'"] if scene else []) + variables:
        cmd += ["--sav", str(ROOT / variable[4:])] if variable.startswith("SAV=") else ["--var", variable]
    code = run_cmd(cmd, out / "run.log", 1800)
    if code == 0 and not all((out / f"{name}_{n:02d}.png").is_file() for n in range(shots)):
        code = 9
    if code == 0 and not japanese:
        (out / "strings.tsv").write_bytes((ROOT / "build/strings.tsv").read_bytes())
    print(f"{name}: {'ok' if code == 0 else f'FAILED {code}'}", flush=True)
    return code


def run(names, japanese, jobs):
    every = {n: r for n, r in rows().items() if r[1] == "both" or not japanese}
    if unknown := set(names) - every.keys():
        raise SystemExit(f"no screen {sorted(unknown)}")
    todo, base = names or list(every), folder(japanese)
    disc = b"" if japanese else hashlib.file_digest(open(build.OUTPUT.with_suffix(".bin"), "rb"), "sha1").digest()
    results = run_pool(todo, lambda n: play(n, every[n], japanese), workers=jobs,
                       key=lambda n: key(every[n], japanese, disc), marker=lambda n: base / n / "done",
                       cost=lambda n: script(every[n][4])[1])
    bad = [n for n, r in results.items() if r.startswith("FAIL")]
    print(f"screens: {len(todo)} rows, {sum(r == 'skipped' for r in results.values())} unchanged, failed: {bad or 'none'}")
    return 1 if bad else 0


def sheets(japanese):
    out = tour.SHEETS.with_name("tour_jp") if japanese else tour.SHEETS
    out.mkdir(parents=True, exist_ok=True)
    groups = {}
    for name, (group, discs, *_) in rows().items():
        if discs == "both" or not japanese:
            groups.setdefault(group, []).extend(sorted((folder(japanese) / name).glob(f"{name}_[0-9][0-9].png")))
    for old in out.glob("screen_*_sheet.png"):
        old.unlink()
    lines, n = [], 0
    for group, shots in groups.items():
        for i, at in enumerate(range(0, len(shots), PER_SHEET)):
            part = shots[at:at + PER_SHEET]
            tour.sheet(out / f"screen_{group}_{i:02d}_sheet.png", part, "--zoom", "2", "--cols", "2")
            lines.append(f"screen_{group}_{i:02d}_sheet\t{' '.join(p.stem for p in part)}\n")
            n += 1
    (out / "screens.tsv").write_text("".join(lines), encoding="utf-8", newline="\n")
    print(f"{n} sheets in {out.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("run", "sheets"))
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jp", action="store_true", help="the original disc")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    if args.command == "run":
        return run(args.names, args.jp, args.jobs)
    sheets(args.jp)


if __name__ == "__main__":
    sys.exit(main())
