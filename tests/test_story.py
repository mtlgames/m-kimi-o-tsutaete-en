"""The story pass reads every line where the player meets it: repeats included, each reply beside its response."""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import branches

SYNOPSIS = branches.ROOT / "docs/synopsis.md"


@pytest.fixture
def script(tmp_path, monkeypatch):
    """A scratch copy of script/ the tools read instead; returns a function that changes one entry's English there."""
    copy = tmp_path / "script"
    shutil.copytree(batches.SCRIPT, copy)
    monkeypatch.setattr(batches, "SCRIPT", copy)

    def change(key, en):
        path = copy / f"MESS0{key[1]}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        entry, = [e for e in (doc["entries"] if isinstance(doc, dict) else doc) if e["id"] == key]
        assert entry["en"] != en
        entry["en"] = en
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return change


def write(out):
    code = batches.chapters(SYNOPSIS, out)
    return code, {p.name: p.read_text(encoding="utf-8") for p in out.glob("*.txt")}


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    code, files = write(tmp_path_factory.mktemp("chapters"))
    assert code == 0
    return files


def test_every_line_is_written(files):
    assert len(files) == 31
    written = {i for text in files.values() for i in re.findall(r"^>> (\S+) \|", text, re.M)}
    assert not [k for k, e in batches.index().items()
                if e["status"] != "data" and e["jp"] and not e.get("dup") and k not in written]
    for text in files.values():
        assert text.endswith(f"## END - {text.count('>> ')} entries\n")


def test_a_changed_repeat_changes_its_chapter(tmp_path, script, files):
    assert batches.twin("m3_1304")  # a copy for translation work: "I'll go if I can."
    script("m3_1304", "I promise to be there.")
    _, after = write(tmp_path)
    assert [n for n in files if files[n] != after[n]] == ["23_haneda_7_diary_small_talk_and_storylines.txt"]


def test_replies_stand_beside_their_responses(files):
    rows = [re.findall(r"^>> (\S+) \| (\w+)", text, re.M) for text in files.values()]
    pairs = {a: b for r in rows for (a, box), (b, _) in zip(r, r[1:]) if box == "reply"}
    assert len(pairs) == 640 and pairs["m3_1304"] == "m3_1308"
    assert all(int(b[3:]) == int(a[3:]) + 4 for a, b in pairs.items())


def test_shared_slots_keep_one_english(script, capsys):
    script("m3_0015", "{x00}: (Something else.)")
    assert batches.check_all(batches.index(), [], False) == 1
    assert "m3_0015: English differs from m1_0015" in capsys.readouterr().out


def test_branch_table():
    every = batches.index()
    options = {slots[0] for event in branches.read() for r in event if r.kind == "choice" for slots in r.options.values()}
    assert options == {k for k, e in every.items() if e["box"] in ("choice2", "choice4", "reply")}
    if not (branches.TREE / "EVENT/EVENT1.BDP").is_file():
        pytest.skip("no unpacked disc")
    assert branches.table(every) == branches.TABLE.read_text(encoding="utf-8")


def outline(files, event):
    """One event of the chapter files: headings as they are, an entry as its message number."""
    found, = re.findall(rf"^-- event {event} --\n(.*?)(?=^-- (?:event|lines no event|the bank's label)|^## END)",
                        "".join(files.values()), re.M | re.S)
    return [int(number) if number else heading
            for number, heading in re.findall(r"^(?:>> m\d_(\d{4}) .*|-- (.*) --)$", found, re.M)]


def lead(n, of):
    return f"option {n} of {of}, then what it leads to"


ONE, END, MET = "one of these, never two", "end of these", "whichever option was picked"
NEVER = "in the data, but the game never picks it"
COLD, WARM = "affection under 50", "affection 50 or more"


# The expected paths below are read by hand from the records on the disc, not from the table.

def test_exam_results_are_alternatives(files):
    """EVENT4 0x5040: her answer depends on option and academics; the two lines after it on academics alone."""
    path = outline(files, "m4:058e0")
    assert path[path.index(444) - 1:] == [
        lead(1, 4), 444, ONE, "academics under 20", 448, "academics 20 to 39 or 40 to 59 or 60 or more", 449, END,
        lead(2, 4), 445, ONE, "academics under 20", 450, "academics 20 to 39", 448,
        "academics 40 to 59 or 60 or more", 449, END,
        lead(3, 4), 446, ONE, "academics under 20 or 20 to 39", 450, "academics 40 to 59 or 60 or more", 448, END,
        lead(4, 4), 447, ONE, "academics under 20 or 20 to 39 or 40 to 59", 450, "academics 60 or more", 448, END,
        MET, ONE, "academics under 40", 453, "academics 40 to 69", 451, "academics 70 or more", 452, END,
        ONE, "academics under 40", 454, "academics 40 to 69 or 70 or more: nothing is shown", END]


# route: she asks him (event, options, her two answers, his two thoughts); he asks her (event, options,
# after the invitation cold and warm: her answer, his thought; after the goodbye cold and warm: her answer, his thought)
WALKS = {
    1: ("16620", (825, 826), (828, 833), (832, 834), "16830", (825, 827), ((836, 835), (837, 834)), ((832, 835), (831, 835))),
    2: ("10b10", (789, 790), (792, 797), (793, 798), "10d20", (789, 791), ((800, 799), (801, 798)), ((796, 799), (795, 799))),
    3: ("10890", (807, 808), (810, 815), (814, 816), "10aa0", (807, 809), ((818, 817), (819, 816)), ((814, 817), (813, 817))),
    4: ("10cc0", (785, 786), (788, 793), (792, 795), "10ed0", (785, 787), ((796, 795), (797, 794)), ((792, 795), (791, 795))),
}


@pytest.mark.parametrize("route", WALKS)
def test_two_walks_home_stay_two_menus(files, route):
    asked, menu, yes, no, asks, second, invited, left = WALKS[route]

    def branch(event, n):
        """What the player can see under option n of 2: the lines when she is cold, and when she is warm."""
        path = outline(files, f"m{route}:{event}")
        begin = path.index(lead(n, 2))
        path = path[begin + 1:path.index(lead(2, 2)) if n == 1 else None]
        assert MET not in path
        seen, now = {COLD: [], WARM: []}, (COLD, WARM)
        for step in path[1:]:
            if isinstance(step, int):
                for level in now:
                    seen[level].append(step)
            else:
                now = {COLD: (COLD,), WARM: (WARM,), NEVER: ()}.get(step, (COLD, WARM))
        return path[0], tuple(seen[COLD]), tuple(seen[WARM])

    assert [branch(asked, n)[:2] for n in (1, 2)] == [(menu[0], yes), (menu[1], no)]
    assert branch(asked, 1)[2] == yes
    assert [branch(asks, n) for n in (1, 2)] == [(second[0], *invited), (second[1], *left)]
    text = next(t for t in files.values() if f"-- event m{route}:{asked} --" in t)
    assert text.count(f">> m{route}_{menu[0]:04d} ") == 2  # the shared option stands in both menus


def test_the_table_keeps_every_slot():
    """The table keeps the five slots of every option, the empty ones too."""
    event, = [e for e in branches.read() if e[0].event == "m4:058e0"]
    last = event[-1]
    assert (last.offset, last.measure) == (0x4E30, 219)
    assert set(last.options.values()) == {("m4_0454", "", "", "", "")}
    assert all(len(slots) == 5 for e in branches.read() for r in e if r.kind == "line" for slots in r.options.values())
