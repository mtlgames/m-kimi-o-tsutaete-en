"""Build a single BIN/CUE from the supported five-track PS1 dump."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import check_rom

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "tools/mkpsxiso/mkpsxiso-2.30-win64"
DISC = "m [emu] - Kimi o Tsutaete (Japan)"
CUE = ROOT / "rom" / f"{DISC}.cue"
OUTPUT = ROOT / "build/m_kimi_o_tsutaete_en.cue"
MARKER = ROOT / "build/marker.cue"  # its own file: the marker check must not replace the English disc under test


def run_iso(tool: str, cwd: Path, *args):
    exe = ISO / f"{tool}.exe"
    if not exe.is_file():
        raise FileNotFoundError(f"Missing {exe}. Run python -X utf8 tools/skill.py fetch_emu.py mkpsxiso")
    result = subprocess.run([exe, *args], cwd=cwd, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(f"{tool} failed ({result.returncode})\n{result.stdout[-2000:].decode(errors='replace')}")


def unpack(stage: Path):
    check_rom.check()
    # dumpsxiso records -x verbatim. Keep the XML portable with its tree.
    run_iso("dumpsxiso", stage, "-x", "tree", "-s", "layout.xml", CUE)


def repack(stage: Path, cue: Path):
    cue.parent.mkdir(parents=True, exist_ok=True)
    run_iso("mkpsxiso", stage, "-y", "-o", cue.with_suffix(".bin").resolve(),
            "-c", cue.resolve(), "layout.xml")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--marker", action="store_true", help="Build the English engine with stress markers")
    parser.add_argument("--identity", action="store_true", help="Change nothing: rebuild the Japanese disc")
    parser.add_argument("--english", action="store_true", help="The English build, which is the default")
    parser.add_argument("--out", type=Path, help=f"CUE path (default: {OUTPUT}, with --marker {MARKER})")
    args = parser.parse_args()
    args.out = args.out or (MARKER if args.marker else OUTPUT)
    if args.marker + args.identity + args.english > 1:
        parser.error("choose one of --marker, --identity and --english")
    args.english = not args.marker and not args.identity
    with TemporaryDirectory() as tmp:
        stage = Path(tmp)
        unpack(stage)
        if args.marker:
            from marker import patch_tree
            patch_tree(stage / "tree")
        if args.english:
            from english import patch_tree, write_lists
            patch_tree(stage / "tree")
        repack(stage, args.out)
        if args.english:
            write_lists(stage / "tree", args.out.parent)
    kind = "English markers" if args.marker else "English" if args.english else "original Japanese, identity build"
    print(f"Built {args.out} ({kind})")


if __name__ == "__main__":
    main()
