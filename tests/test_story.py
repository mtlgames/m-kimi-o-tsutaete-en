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


def test_every_line_is_written(tmp_path):
    code, files = write(tmp_path / "ch")
    assert code == 0 and len(files) == 31
    written = {i for text in files.values() for i in re.findall(r"^>> (\S+) \|", text, re.M)}
    assert not [k for k, e in batches.index().items()
                if e["status"] != "data" and e["jp"] and not e.get("dup") and k not in written]
    for text in files.values():
        assert text.endswith(f"## END - {text.count('>> ')} entries\n")


def test_a_changed_repeat_changes_its_chapter(tmp_path, script):
    _, before = write(tmp_path / "a")
    assert batches.twin("m3_1304")  # a copy for translation work: "I'll go if I can."
    script("m3_1304", "I promise to be there.")
    _, after = write(tmp_path / "b")
    assert [n for n in before if before[n] != after[n]] == ["23_haneda_7_diary_small_talk_and_storylines.txt"]


def test_replies_stand_beside_their_responses(tmp_path):
    _, files = write(tmp_path / "ch")
    rows = [re.findall(r"^>> (\S+) \| (\w+)", text, re.M) for text in files.values()]
    pairs = {a: b for r in rows for (a, box), (b, _) in zip(r, r[1:]) if box == "reply"}
    assert len(pairs) == 640 and pairs["m3_1304"] == "m3_1308"
    assert all(int(b[3:]) == int(a[3:]) + 4 for a, b in pairs.items())


def test_shared_slots_keep_one_english(script, capsys):
    script("m3_0015", "{x00}: (Something else.)")
    assert batches.check_all(batches.index(), [], False) == 1
    assert "m3_0015: English differs from m1_0015" in capsys.readouterr().out


def test_branch_table():
    table = branches.read()
    every = batches.index()
    assert set(table) == {k for k, e in every.items() if e["box"] in ("choice2", "choice4", "reply")}
    assert table["m1_0712"] == ("m1_0710", [["m1_0743", "m1_0716"], ["m1_0738"], ["m1_0739"], ["m1_0740"], ["m1_0741"]])
    if not (branches.TREE / "EVENT/EVENT1.BDP").is_file():
        pytest.skip("no unpacked disc")
    assert branches.table() == branches.TABLE.read_text(encoding="utf-8")
