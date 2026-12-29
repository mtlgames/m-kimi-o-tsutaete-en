"""The one-command check (the pre-commit hook runs it): the dump's hash, every test, the translation gate (text lint,
story verdicts, graphics rectangles) and the English disc's write check. About a minute.

    python -X utf8 tools/check.py

The steps don't depend on each other, so they run at the same time. Exit 1 if any step fails.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = [["tools/check_rom.py"], ["tools/check_translation.py"], ["tools/check_build.py"], *(["-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider", f"tests/{p.name}"]
                                 for p in sorted((ROOT / "tests").glob("test_*.py")))]


def main():
    runs = [subprocess.Popen([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8") for step in STEPS]
    failed = []
    for step, run in zip(STEPS, runs):
        out = run.communicate()[0]
        print("==", " ".join(step))
        print(out, end="", flush=True)
        if run.returncode:
            failed.append(" ".join(step))
    print("check: " + (f"FAILED ({'; '.join(failed)})" if failed else "ok"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
