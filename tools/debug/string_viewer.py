"""String viewer runner: render any range of MESS01..04.BDP IDs in the game's real dialogue box.

Boots cold into the selected heroine route via tools/debug/warp.lua in viewer mode, overrides
expand_mess(bank, id) (0x8001D28C) across [start..end], logs `TEXT m<route>_<id>` for textcover.py,
captures every dialogue page, and builds a 2x-zoomed dialogue-box contact sheet.

Usage:
    python -X utf8 tools/debug/string_viewer.py --route 1 --start 230 --end 235 --out work/qa/viewer_test
"""
from __future__ import annotations

import argparse
import glob
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

DEFAULT_ROM = ROOT / "rom/m [emu] - Kimi o Tsutaete (Japan).cue"
WARP_LUA = ROOT / "tools/debug/warp.lua"
# Dialogue box crop in 320x240 frame (bottom text box)
DIALOG_CROP = "0,152,320,84"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rom", default=str(DEFAULT_ROM), help="Disc .cue path (default: original JP disc)")
    ap.add_argument("--route", type=int, default=1, choices=(1, 2, 3, 4), help="MESS bank 1..4 (default: 1)")
    ap.add_argument("--start", type=int, required=True, help="First MESS string ID (inclusive)")
    ap.add_argument("--end", type=int, required=True, help="Last MESS string ID (inclusive)")
    ap.add_argument("--out", required=True, help="Output directory for frames, log.txt, and sheet.png")
    ap.add_argument("--frames", type=int, help="Max frames (default: 2600 + 180 * count)")
    ap.add_argument("--no-sheet", action="store_true", help="Skip building dialogue-box contact sheet")
    a = ap.parse_args(argv)

    if a.end < a.start:
        ap.error("--end must be >= --start")
    count = a.end - a.start + 1
    frames = a.frames or (2600 + count * 180)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    cmd = [
        sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"),
        a.rom, "--out", str(out),
        "--script", str(WARP_LUA),
        "--var", f"VIEW_ROUTE={a.route - 1}",
        "--var", f"VIEW_START={a.start}",
        "--var", f"VIEW_END={a.end}",
        "--debugger", "--frames", str(frames), "--smoke",
    ]
    r = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL)
    if r.returncode != 0:
        return r.returncode

    shots = sorted(glob.glob(str(out / f"m{a.route}_*.png")))
    print(f"viewer: captured {len(shots)} page shots for MESS0{a.route} [{a.start}..{a.end}] in {out}")
    if not shots:
        print("viewer: ERROR no page shots captured!", file=sys.stderr)
        return 1

    if not a.no_sheet:
        sheet_cmd = [
            sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"),
            *shots, "--out", str(out / "sheet.png"),
            "--crop", DIALOG_CROP, "--zoom", "2", "--cols", "2",
        ]
        sr = subprocess.run(sheet_cmd, cwd=ROOT, stdin=subprocess.DEVNULL)
        if sr.returncode != 0:
            return sr.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
