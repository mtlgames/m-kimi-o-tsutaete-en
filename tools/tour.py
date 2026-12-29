"""Phase 8 QA tour of the built disc: every message in the game's own box, cold boot per block, then contact sheets.

    python -X utf8 tools/tour.py plan                 blocks, passes and frames, nothing run
    python -X utf8 tools/tour.py run [BLOCK ..]       play the blocks whose text or code changed (work/qa/tour_run/)
    python -X utf8 tools/tour.py sheets               contact sheets in work/qa/tour_en/ from the shots
    python -X utf8 tools/tour.py run --jp ev_1_00 ..  the same on the original disc (work/qa/tour_run_jp/)

Blocks (tools/debug/tour.lua plays them):
  ev_<route>_<n>   events through the game's event engine: backdrop, portrait, every line and choice box
  di_<route>_<n>   pages of the exchange diary: her answer to a reply, then the next entry, as the game prints them
The screens (menus, name entry, save and load) are in tools/debug/screens.tsv, run by tools/screens.py.
A block is skipped while its strings, the engine code and the scripts are unchanged. Exit 1 if a block fails.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from struct import unpack_from

import bdp
import branches
import build
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool  # noqa: E402

ROOT = build.ROOT
RUN = ROOT / "work/qa/tour_run"
SHEETS = ROOT / "work/qa/tour_en"
WARP, TOUR = ROOT / "tools/debug/warp.lua", ROOT / "tools/debug/tour.lua"
ENGINE = [WARP, TOUR, *(ROOT / "tools" / n for n in ("english.py", "layout.py", "marker.py", "english.asm", "vwf.asm",
                                                     "name.asm", "bdp.py", "tbl.py")), ROOT / "script/exe.json"]
REDRAWS = [ROOT / "tools/gfx.py", ROOT / "tools/gfx_rows.py"]  # the diary's date bar and tabs; no event draws them
SHARED = 230  # the first slots are the same text in all four banks: shown once, on route 1
DIARY = range(174, 294)  # event numbers of the 40 diary days: entry, replies, response
BLOCK = 9000  # frames of events per cold boot
BOX = "0,152,320,84"


def rows(route):
    return json.loads((ROOT / f"script/MESS0{route}.json").read_text(encoding="utf-8"))


def pages(row):
    return row["en"].count("{k}{n}") + 1


def cost(new, seen):
    return 26 * sum(new) + 9 * seen


def events(route):
    """[(number, records)] of a route's events that show text, without the diary entries and responses."""
    data, = bdp.unpack((branches.TREE / f"EVENT/EVENT{route}.BDP").read_bytes())
    starts, numbers = unpack_from(f"<{branches.EVENTS}I", data), {}
    for n, start in enumerate(starts):  # the first diary days have a second number, 80..91: use the diary one
        if start not in numbers or n in DIARY and numbers[start] not in DIARY:
            numbers[start] = n
    for event in branches.read():
        head, _, at = event[0].event.partition(":")
        if head != f"m{route}":
            continue
        n = numbers[int(at, 16)]
        if n not in DIARY:
            yield n, event
            continue
        for r in event:  # a diary day: only its replies are a choice box of the event engine
            if r.kind == "choice":
                yield numbers[r.offset], [r]


def shown(event, option, level):
    """Message ids of one pass: the choice records' options, and the slot each line shows."""
    out = []
    for r in event:
        if r.kind == "choice":
            out += [m for n in sorted(r.options) for m in r.options[n]]
        else:
            slots = r.options.get(option, next(iter(r.options.values())))
            if slots[level]:
                out.append(slots[level])
    return out


def passes(route):
    """[(event, option position, level, message or None, frames)]: greedy, until every line of the route is shown."""
    script = {r["id"]: r for r in rows(route) if r["en"]}
    want = {i for i, r in script.items() if r["box"] not in ("diary", "response")
            and (route == 1 or r["slot"] >= SHARED)}
    single, out = None, []
    for number, event in events(route):
        options = max((r.options for r in event if r.kind == "choice"), key=len, default={0: ()})
        if len(event) == 1 and event[0].kind == "line" and single is None:
            single = number
        tries = [(shown(event, o, level), position, o, level)
                 for position, o in enumerate(sorted(options)) for level in range(4)]
        while True:
            ids, position, _, level = max(tries, key=lambda t: len(want & set(t[0])))
            new = want & set(ids)
            if not new:
                break
            want -= new
            out.append((number, position, level, None,
                        260 + cost([pages(script[i]) for i in new], len(set(ids) - new))))
    for i in sorted(want):  # lines no event picks: borrow a one-line event's box
        out.append((single, 0, 0, script[i]["slot"], 230 + 26 * pages(script[i])))
    return out


def diary(route):
    """[(first, second)] message slots per page. Entry k comes after an answer to entry k - 1; the first has none."""
    boxes = {r["slot"]: r["box"] for r in rows(route) if r["en"]}
    days, day = [], None
    for slot in sorted(boxes):
        if boxes[slot] == "diary" and (day is None or day[1]):
            day = ([], [])
            days.append(day)
        if boxes[slot] in ("diary", "response"):
            day[boxes[slot] == "response"].append(slot)
    out = [(0xFFFF, entry) for entry in days[0][0]]
    for before, now in zip(days, days[1:] + days[1:2]):
        answers = before[1] or [0xFFFF]  # route 1 ends with an entry nobody answers
        out += [(answers[i % len(answers)], now[0][i % len(now[0])]) for i in range(max(len(answers), len(now[0])))]
    return out


def blocks():
    """{name: (job for tour.lua, frames, message ids)}"""
    out = {}
    for route in range(1, 5):
        group, total, n = [], 0, 0
        todo = passes(route)
        for i, p in enumerate(todo):
            group.append(p)
            total += p[4]
            if total >= BLOCK or i == len(todo) - 1:
                out[f"ev_{route}_{n:02d}"] = ({"route": route - 1, "events": [g[:4] for g in group]}, total)
                group, total, n = [], 0, n + 1
        book = diary(route)
        size = -(-len(book) // -(-len(book) // 40))  # the calendar has 40 diary days: a later entry shows no real date
        for n, at in enumerate(range(0, len(book), size)):
            part = book[at:at + size]
            out[f"di_{route}_{n:02d}"] = ({"route": route - 1, "diary": part}, 125 * len(part))
    return out


def lua(value):
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}={lua(v)}" for k, v in value.items()) + "}"
    if isinstance(value, (list, tuple)):
        return "{" + ",".join(lua(v) for v in value if v is not None) + "}"
    return str(value)


def text_key(job):
    """The English the block can show. Events: the whole route's lines of those events, found by number."""
    route = job["route"] + 1
    script = {r["slot"]: r["en"] for r in rows(route)}
    if "diary" in job:
        return "\n".join(script.get(i, "") for pair in job["diary"] for i in pair)
    by_number = dict(events(route))
    ids = {m for number, option, level, message in job["events"]
           for r in by_number.get(number, []) for cell in r.options.values() for m in cell if m}
    ids |= {f"m{route}_{message:04d}" for _, _, _, message in job["events"] if message is not None}
    return "\n".join(script[int(i[3:])] for i in sorted(ids))


def key(job, japanese):
    h = hashlib.sha256()
    for path in [WARP, TOUR] if japanese else ENGINE + REDRAWS if "diary" in job else ENGINE:
        h.update(path.read_bytes())
    h.update(json.dumps(job).encode())
    if not japanese:
        h.update(text_key(job).encode())
    return h.hexdigest()


def play(name, job, frames, japanese):
    out = (RUN.with_name("tour_run_jp") if japanese else RUN) / name
    if out.is_dir():
        for old in out.glob("*.png"):
            old.unlink()
    out.mkdir(parents=True, exist_ok=True)
    (out / "job.lua").write_text(f"return {lua(job)}\n", encoding="utf-8", newline="\n")
    scene = "diary_read" if "diary" in job else "event_route1_intro"
    path = (out / "job.lua").relative_to(ROOT).as_posix()
    cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(build.CUE if japanese else build.OUTPUT),
           "--out", str(out), "--script", str(WARP), "--script", str(TOUR), "--var", f"SCENE='{scene}'",
           "--var", f"JOB=dofile(ROOT .. '{path}')", "--debugger", "--frames", str(3000 + 3 * frames),
           "--timeout", "3000", "--stall", "600"]
    code = run_cmd(cmd, out / "run.log", 3300)
    if code == 0 and "TOUR_DONE" not in (out / "log.txt").read_text(encoding="utf-8", errors="replace"):
        code = 9  # out of frames: something waited for a button the script did not press
    if code == 0 and not japanese:
        (out / "strings.tsv").write_bytes((ROOT / "build/strings.tsv").read_bytes())
    print(f"{name}: {'ok' if code == 0 else f'FAILED {code}'}", flush=True)
    return code


def run(names, japanese, jobs):
    every = blocks()
    if unknown := set(names) - every.keys():
        raise SystemExit(f"no block {sorted(unknown)}")
    todo = names or list(every)
    base = RUN.with_name("tour_run_jp") if japanese else RUN
    if not names and not japanese:  # a changed plan leaves no stale block behind
        for old in base.glob("[ed][vi]_*"):
            if old.name not in every:
                for f in old.iterdir():
                    f.unlink()
                old.rmdir()
    results = run_pool(todo, lambda n: play(n, *every[n], japanese), workers=jobs,
                       key=lambda n: key(every[n][0], japanese), marker=lambda n: base / n / "done",
                       cost=lambda n: every[n][1])
    bad = [n for n, r in results.items() if r.startswith("FAIL")]
    print(f"tour: {len(todo)} blocks, {sum(r == 'skipped' for r in results.values())} unchanged, failed: {bad or 'none'}")
    return 1 if bad else 0


def sheet(out, shots, *args):
    subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "sheet.py"), *map(str, shots), "--out", str(out),
                    *args], cwd=ROOT, check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)


def sheets():
    """Dialogue as text-box crops by message id, choices and diary as wider crops. Sixteen or fewer shots a sheet."""
    SHEETS.mkdir(parents=True, exist_ok=True)
    kinds = {"text": (r"m(\d)_(\d+)_p\d+", 16, ["--crop", BOX, "--zoom", "2", "--cols", "2"]),
             "choice": (r"c_m(\d)_(\d+)", 12, ["--crop", "24,40,272,112", "--zoom", "2", "--cols", "2"]),
             "diary": (r"d_m(\d)_(\d+)_(\d+)_\d", 6, ["--crop", "8,16,304,208", "--zoom", "2", "--cols", "2"])}
    made = []
    for kind, (pattern, size, args) in kinds.items():
        by_route = defaultdict(dict)
        for path in RUN.glob("*/*.png"):
            if m := re.fullmatch(pattern, path.stem):
                by_route[m[1]].setdefault(path.name, path)
        for route, found in sorted(by_route.items()):
            shots = [found[n] for n in sorted(found, key=lambda n: (n.split("_")[-2 if kind == "diary" else 1:], n))]
            for n, at in enumerate(range(0, len(shots), size)):
                made.append((SHEETS / f"{kind}_{route}_{n:03d}_sheet.png", shots[at:at + size], args))
    keep = {out.name for out, _, _ in made}
    for old in SHEETS.glob("*_sheet.png"):
        if old.name.split("_")[0] in kinds and old.name not in keep:
            old.unlink()
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda job: sheet(job[0], job[1], *job[2]), made))
    index = "".join(f"{out.stem}\t{' '.join(p.stem for p in shots)}\n" for out, shots, _ in made)
    (SHEETS / "index.tsv").write_text(index, encoding="utf-8", newline="\n")
    print(f"{len(made)} sheets in {SHEETS.relative_to(ROOT)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("plan", "run", "sheets"))
    parser.add_argument("names", nargs="*")
    parser.add_argument("--jp", action="store_true", help="play the original disc")
    parser.add_argument("--jobs", type=int, default=6)
    args = parser.parse_args()
    if args.command == "plan":
        every = blocks()
        for name, (job, frames) in every.items():
            print(name, len(job.get("events") or job["diary"]), "passes", frames, "frames")
        print(f"{len(every)} blocks, {sum(f for _, f in every.values())} frames and a boot each")
        return 0
    if args.command == "sheets":
        return sheets()
    return run(args.names, args.jp, args.jobs)


if __name__ == "__main__":
    sys.exit(main())
