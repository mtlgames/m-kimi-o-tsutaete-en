"""Phase 5. Regenerate missing or stale evidence, then verify the marker disc."""
import json
from pathlib import Path
from struct import unpack_from
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image

import bdp
import build
import check_rom
import extract
import marker_tour
import widths
from marker import QA, TORTURE
from skill import SCRIPTS


def run(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=build.ROOT,
                   stdin=subprocess.DEVNULL, check=True)


def ensure_tour():
    stamp = marker_tour.STAMP
    if stamp.exists() and stamp.read_text().strip() == marker_tour.signature() != "":
        print("Verified cached marker disc and cold-boot evidence")
        return
    run("tools/build.py", "--marker")
    inputs = marker_tour.sources()
    if marker_tour.tour(marker_tour.SCENES):
        raise RuntimeError("Marker tour failed")
    if inputs != marker_tour.sources():
        raise RuntimeError("Build inputs changed during tour")
    digest = marker_tour.signature()
    if not digest:
        raise RuntimeError("Incomplete marker evidence")
    stamp.write_text(digest + "\n", encoding="ascii")


def verify_disc():
    """Read the finished ISO, including the actual pointer targets after relocation."""
    strings = {}
    for line in (QA / "markers.tsv").read_text(encoding="utf8").splitlines():
        key, _, text = line.split("\t")
        strings[key] = text
    with TemporaryDirectory() as tmp:
        tree = Path(tmp) / "tree"
        build.run_iso("dumpsxiso", Path(tmp), "-x", "tree", "-s", "layout.xml", build.OUTPUT)
        exe = (tree / "SLPS_003.93").read_bytes()
        for n in range(1, 5):
            payload, = bdp.unpack((tree / f"EVENT/MESS0{n}.BDP").read_bytes())
            magic, count, *lines, tail = payload.split(b"\r\n")
            if magic != extract.MAGIC or tail or len(lines) != int(count):
                raise ValueError(f"Bad message bank {n}")
            for row in json.loads((build.ROOT / f"script/MESS0{n}.json").read_text(encoding="utf8")):
                key = row["id"]
                expected = (extract.JP.encode(row["jp"]) if row["status"] == "data"
                            else strings[key].encode("ascii"))
                if lines[row["slot"]] != expected:
                    raise ValueError(f"Bad on-disc message {key}")
    off = extract.file_offset
    literals = {pc: addr for addr, pc in extract.literal_refs(exe)}
    for row in json.loads((build.ROOT / "script/exe.json").read_text(encoding="utf8")):
        key = row["id"]
        if key not in strings:
            continue
        refs = [unpack_from("<I", exe, off(int(p, 16)))[0] for p in row["ptr"]]
        refs.extend(literals[int(p, 16)] for p in row["lui"])
        if not refs or any(not exe.startswith(strings[key].encode("cp932") + b"\0", off(a)) for a in refs):
            raise ValueError(f"Bad EXE reference to {key}")
    card = (QA / "save_test/memcard1.mcd").read_bytes()
    title = strings["e8006CF74"].encode("cp932")
    if not card.startswith(b"SC\x13\x01" + title + b"\0", 8192):
        raise ValueError("Game-written card title did not round-trip")
    print(f"Verified {len(strings)} on-disc rows, EXE references and a game-written save title")
    return strings, exe[off(0x8006DE24):off(0x8006DE24)+94*11]


def verify_shots():
    strings, font = verify_disc()

    def ink(name, x, y, text, colour=None):
        with Image.open(QA / (name + ".png")) as shot:
            for i, ch in enumerate(text):
                pos = (ord(ch)-33)*11
                expected = font[pos:pos+11] if ch != " " else bytes(11)
                def lit(dx, dy):
                    pixel = shot.getpixel((x+6*i+dx, y+dy))
                    return pixel == colour if colour else min(pixel) > 220
                actual = bytes(sum(128 >> dx for dx in range(6) if lit(dx, dy)) for dy in range(11))
                if actual != expected or (ch != " " and not any(actual)):
                    raise ValueError(f"{name} at {x+6*i},{y}: expected {ch!r}, got {actual.hex()}")

    for scene, key, pages in (("page1", "m1_0627", 3), ("page3", "m3_0234", 2),
                              ("ascii", "m1_0231", 1), ("event_route1_intro", "m1_0230", 1)):
        name = "Smith" if scene == "event_route1_intro" else "WallaceW"
        text = strings[key].replace("/x00", name).replace("\x7f", "/").removesuffix("/k")
        if scene == "ascii" and TORTURE not in text.replace("/n", ""):
            raise ValueError("Missing ASCII stress case")
        parts = text.split("/k/n")
        if len(parts) != pages:
            raise ValueError(key)
        for page, part in enumerate(parts, 1):
            shot = scene + ("/final" if scene == "event_route1_intro" else f"/{key}_p{page}")
            for i, line in enumerate(part.split("/n")):
                ink(shot, 40, 160+16*i, line)
    for i in range(2):
        ink("prologue_quiz/final", 40, 74+30*i, strings[f"m1_{43+i:04d}"])
    for i in range(4):
        ink("diary_choices/final", 40, 58+20*i, strings[f"m1_{899+i:04d}"])
    diary = strings["m1_0897"] + "/n" + strings["m1_0904"]
    for i, line in enumerate(diary.split("/n")):
        ink("diary_stress/final", 32+144*(i//8), 66+16*(i%8), line, (57,)*3)
    for y, address in zip((87, 103, 118), ("1273C", "12878", "12728")):
        ink("load_menu/final", 88, y, strings["e800" + address])
    for scene, y, address in [
        ("parttime_jobs", 110, "10134"), ("weekend_job", 110, "AD964"),
        ("weekend_job", 125, "AD974"), ("weekend_job", 140, "10154"),
        ("school_map", 120, "ADA20"), ("shop_items", 120, "AD9A0"),
        ("shop_items", 135, "AD9FC"),
    ]:
        ink(scene + "/final", 205, y, strings["e800" + address])
    for scene, address in [("name_entry_kata", "12DA0"), ("birthday_entry", "12D78"),
                           ("bloodtype_entry", "12D5C")]:
        ink(scene + "/final", 25, 202, strings["e800" + address][:18])
    ink("daily_ability/final", 138, 27, strings["e80010044"], (8, 0, 0))
    print("Verified glyph pixels, both dialogue paths, page waits, names, choices, diary and UI")


def main():
    check_rom.check()
    ensure_tour()
    widths.export()
    verify_shots()
    run(Path(SCRIPTS) / "boxes.py", widths.TEXT, widths.BOXES)


if __name__ == "__main__":
    main()
