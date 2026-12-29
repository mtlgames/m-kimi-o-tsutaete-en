"""Text reviews by the review agent, up to --jobs at a time. Reports: work/review/NAME.md, work/qa/story/reports/NAME.md.

    python -X utf8 tools/review.py batch b001 b002-b004 ..   one report per pairs file work/review/NAME.txt
    python -X utf8 tools/review.py story NAME ..             one report per chapter file, then its verdict
    python -X utf8 tools/review.py fixes OUT.tsv REPORT ..   collect the reports' FIX lines (later reports win)

A report newer than its input is kept: delete it to run that review again.
"""
import argparse
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryFile

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"


def read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def prompt(kind, source):
    text = source.read_text(encoding="utf-8")
    routes = sorted(set(re.findall(r">> m([1-4])_", text)))
    parts = [read("docs/reviewer-brief.md" if kind == "batch" else "docs/story-reviewer-brief.md"),
             read("glossary.md"), read("docs/style-reference.md"), read("docs/synopsis.md").split("## Chapters")[0]]
    parts += [read(f"docs/synopsis/route{r}.md") for r in routes]
    return "\n\n---\n\n".join([*parts, f"# Text to review: {source.stem}\n\n{text}"])


def written(report):
    """The agent writes its last message in one go; the assessment is its last section."""
    return report.exists() and bool(report.read_text(encoding="utf-8", errors="replace")
                                    .partition("### Assessment")[2].strip())


def stop(process):
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        process.kill()
    process.wait()


def run(kind, source, report, spec):
    if report.exists() and report.stat().st_mtime > source.stat().st_mtime:
        return f"{source.stem}: kept"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.unlink(missing_ok=True)
    with TemporaryFile() as given, TemporaryFile() as err:
        given.write(prompt(kind, source).encode("utf-8"))
        given.seek(0)
        r = subprocess.Popen([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts/review_agent.py"), spec, "--out",
                              str(report)], stdin=given, stdout=subprocess.DEVNULL, stderr=err)
        end = time.monotonic() + 1500
        while r.poll() is None and not written(report) and time.monotonic() < end:
            time.sleep(1)
        if r.poll() is None:  # codex can hang after its report is written: stop this run, by its own PID
            try:
                r.wait(15)
            except subprocess.TimeoutExpired:
                stop(r)
        if not written(report):
            err.seek(0)
            return f"{source.stem}: FAILED {err.read().decode('utf-8', 'replace')[-300:]}"
    text = report.read_text(encoding="utf-8")
    said = text.split("### Assessment")[-1].strip().splitlines()
    return f"{source.stem}: {len(re.findall(r'^`?FIX ', text, re.M))} fixes; {said[0][:160] if said else 'no assessment'}"


def collect(out, reports):
    rows, bad = {}, 0
    for path in reports:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if m := re.match(r"\s*[-*]?\s*`?FIX\s+(\w+)\s*\|\s?(.*?)`?\s*$", line):
                rows[m[1]] = m[2]
            elif "FIX " in line[:8]:
                bad += 1
                print(f"{path}: unreadable: {line[:100]}")
    Path(out).write_text("".join(f"{i}\t{en}\n" for i, en in rows.items()), encoding="utf-8", newline="\n")
    print(f"{out}: {len(rows)} fixes")
    return 1 if bad else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("kind", choices=("batch", "story", "fixes"))
    parser.add_argument("names", nargs="+")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--agent", default="codex")
    args = parser.parse_args()
    if args.kind == "fixes":
        return collect(args.names[0], args.names[1:])
    folder, reports = (ROOT / "work/review",) * 2 if args.kind == "batch" else (STORY / "chapters", STORY / "reports")
    with ThreadPoolExecutor(args.jobs) as pool:
        jobs = [pool.submit(run, args.kind, folder / f"{n}.txt", reports / f"{n}.md", args.agent) for n in args.names]
        lines = []
        for job in jobs:
            lines.append(job.result())
            print(lines[-1], flush=True)
    return 1 if any("FAILED" in line for line in lines) else 0


if __name__ == "__main__":
    sys.exit(main())
