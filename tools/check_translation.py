"""Phase 6 check: every text entry translated and fitting, every chapter passed by the story review, every graphics row
redrawn inside its rectangles.

    python -X utf8 tools/check_translation.py

The story gate reads the chapter files under work/qa/story, so they are written anew first: a line changed after its
chapter's review fails the gate until the chapter is reviewed again (tools/review.py story NAME).
"""
import subprocess
import sys

from skill import SKILL

from build import ROOT

STORY = "work/qa/story"
GATE = f"{SKILL}/scripts/qa_gate.py"


def start(*args):
    return subprocess.Popen([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8")


def finish(name, run):
    out = run.communicate()[0].strip().splitlines()
    print(f"== {name}: {'FAILED' if run.returncode else 'ok'}")
    print("\n".join(out[-40:] if run.returncode else out[-1:]), flush=True)
    return run.returncode != 0


def main():
    side = [("text", start("tools/batches.py", "lint")), ("graphics", start("tools/gfx.py", "check"))]
    failed = finish("chapters", start("tools/batches.py", "chapters"))
    failed |= finish("manifest", start(GATE, "init", f"{STORY}/manifest.tsv", f"{STORY}/chapters", "--glob", "*.txt"))
    failed |= finish("story pass", start(GATE, "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts"))
    for name, run in side:
        failed |= finish(name, run)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
