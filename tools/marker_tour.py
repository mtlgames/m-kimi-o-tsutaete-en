"""Cold boots for the marker width gate. Extra scene names select a subset."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
from pathlib import Path
import subprocess
import sys

from skill import SCRIPTS
from marker import QA
from build import ROOT, OUTPUT

SCENES = {
    "boot": 0, "save_test": 6100, "daily_ability": 2900, "daily_personality": 2930,
    "school_map": 2900, "parttime_jobs": 2900, "shop_items": 2900, "weekend_job": 2900,
    "name_entry_kata": 1900, "birthday_entry": 1900, "bloodtype_entry": 1900,
    "load_menu": 2100, "diary_stress": 3100, "diary_choices": 3500,
    "credits": 3200, "event_route1_intro": 2770, "prologue_quiz": 3650,
    "ascii": 231, "page1": 627, "page3": 234, "error": 9999,
}


def capture(scene):
    frames = SCENES[scene]
    out = QA / scene
    args = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"),
            str(OUTPUT), "--out", str(out), "--smoke"]
    if scene == "boot":
        args.extend(["--route", "tools/routes/boot.txt"])
    else:
        args.extend(["--script", "tools/debug/warp.lua", "--debugger", "--var", "TRACE_BOX=1"])
        if scene == "save_test":
            args.extend(["--var", "SCENE='save_menu'", "--route-str",
                         "3100 -;6 circle;100 -;6 circle;90 -;6 circle;1100 -;6 circle;240 -;6 circle;180 -;6 circle;1300 -",
                         "--shots", "3900,4050,4200,4350,4560,4720,4850,5100,5500"])
        elif scene in ("ascii", "page1", "page3", "error"):
            route = 2 if scene == "page3" else 0
            args.extend(["--var", f"VIEW_ROUTE={route}", "--var", f"VIEW_START={frames}",
                         "--var", f"VIEW_END={frames}", "--var", "SURNAME='WallaceW'",
                         "--frames", "3500"])
        else:
            args.extend(["--var", f"SCENE='{scene}'", "--frames", str(frames),
                         "--var", "SURNAME='Smith'"])
            if frames > 2800:
                args.extend(["--shots", ",".join(map(str,range(2400,frames,150)))])
    r = subprocess.run(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT)
    print(scene, "OK" if not r.returncode else r.stdout[-600:].decode(errors="replace"), flush=True)
    return r.returncode


STAMP = QA / "tour.sha256"


def sources():
    paths = [OUTPUT, OUTPUT.with_suffix(".bin"), QA / "markers.tsv", Path(__file__)]
    paths.extend(ROOT / "tools" / name for name in (
        "build.py", "extract.py", "marker.py", "bdp.py", "tbl.py", "english.asm",
        "debug/warp.lua", "routes/boot.txt"))
    return digest(paths)


def signature():
    """Bind proof frames to the exact input disc, build code and cold boot routes."""
    paths = []
    for scene in SCENES:
        paths.extend([QA / scene / "log.txt", QA / scene / "final.png"])
        paths.extend(sorted((QA / scene).glob("m*_p*.png")))
    paths.extend([QA / "save_test/memcard1.mcd", QA / "save_test/f004200.png"])
    inputs, shots = sources(), digest(paths)
    return inputs + shots if inputs and shots else ""


def digest(paths):
    h = hashlib.sha256()
    for path in paths:
        if not path.is_file():
            return ""
        with path.open("rb") as f:
            h.update(hashlib.file_digest(f, "sha256").digest())
    return h.hexdigest()


def tour(scenes):
    with ThreadPoolExecutor(max_workers=4) as pool:
        codes = list(pool.map(capture, scenes))
    return int(any(codes))


if __name__ == "__main__":
    sys.exit(tour(sys.argv[1:] or SCENES))
