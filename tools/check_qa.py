"""Phase 8 check: the English disc was seen in the emulator, all of it, and passed. About a minute.

    python -X utf8 tools/check_qa.py            verdicts, text coverage, centred boxes, smoke boot
    python -X utf8 tools/check_qa.py init       after a tour: hash the sheets and the disc into work/qa/manifest.tsv

- qa_gate.py: every contact sheet of tools/tour.py and tools/screens.py has an ok or fixed verdict of the visual
  reviewer (docs/visual-qa-brief.md), and the sheets belong to the disc in build/.
- textcover.py: every string of the disc was shown in the tour, or docs/text_unshown.tsv says why it can't be.
- inkbox.py: the redrawn labels are centred in their buttons on the tour's own shots.
- smoke: the disc boots cold to the title screen.
"""
import subprocess
import sys

import build
from skill import SCRIPTS

QA = build.ROOT / "work/qa"
SHOTS = QA / "tour_run/screens"
OPTIONS = ["--build", str(build.OUTPUT.with_suffix(".bin")), "--text-src", "script/**", "--export", "build/text.tsv",
           "--cover", str(QA / "tour_run"), "--strings", "build/strings.tsv"]
# shot, ink colour, the insides of its buttons (x,y,width,height), measured on the original's shots. The buttons are
# gradients, so ink goes by colour. The choice boxes, profile cards and YES/NO are not here: the original starts the
# choices at the left edge, and gfx.py holds the cards to their rectangles.
CENTRED = [
    ("title/title_01.png", "255,250,250", ["71,155,80,18", "173,158,76,20"]),
    ("reply/reply_02.png", "156,156,180", ["120,84,88,16", "120,108,88,16", "120,132,88,16"]),
    ("system/system_01.png", "238,238,238", ["88,84,89,16", "88,108,89,16", "88,133,89,16"]),
    ("spots/spots_03.png", "156,156,180", ["117,50,93,20"]),
    ("spots/spots_03.png", "238,238,238", ["129,74,71,14", "129,90,71,14", "129,106,71,14", "129,122,71,14"]),
    ("jobs/jobs_01.png", "238,238,238", ["80,90,105,14", "80,106,105,14", "80,122,105,14"]),
    ("jobs/jobs_01.png", "57,49,32", ["83,138,99,13"]),
    *((f"captions/captions_{n:02d}.png", "8,0,0", ["141,25,151,14"]) for n in range(7)),
]


def tool(name, *args):
    return [sys.executable, "-X", "utf8", f"{SCRIPTS}/{name}", *map(str, args)]


def steps():
    yield "verdicts", tool("qa_gate.py", "check", QA / "manifest.tsv", QA / "verdicts")
    yield "text coverage", tool("textcover.py", QA / "tour_run", "build/strings.tsv", "--waive", "docs/text_unshown.tsv")
    for shot, ink, rects in CENTRED:
        yield f"centred {shot}", tool("inkbox.py", SHOTS / shot, *rects, "--ink", ink, "--diff", 14)
    yield "smoke", tool("emu.py", build.OUTPUT, "--out", QA / "smoke", "--route", "tools/routes/boot.txt", "--smoke")


def main():
    if sys.argv[1:] == ["init"]:
        return subprocess.run(tool("qa_gate.py", "init", QA / "manifest.tsv", QA / "tour_en", *OPTIONS),
                              cwd=build.ROOT).returncode
    runs = [(name, subprocess.Popen(cmd, cwd=build.ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, encoding="utf-8")) for name, cmd in steps()]
    failed = []
    for name, run in runs:
        out = run.communicate()[0].strip().splitlines()
        print(f"== {name}\n" + "\n".join(out[-15:]))
        if run.returncode:
            failed.append(name)
    print("check_qa: " + (f"FAILED ({', '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
