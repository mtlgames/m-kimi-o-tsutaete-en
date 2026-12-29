"""The English layout: letter widths against the disc's own font, wrapping, labels and copies."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build
import english
import layout
import scriptfmt


def test_font_widths_match_the_disc():
    stage = build.ROOT / "work/disc/tree/SLPS_003.93"
    if not stage.is_file():
        pytest.skip("no unpacked disc")
    exe = bytearray(stage.read_bytes())
    layout.justify(exe, english.BASE)  # raises when a letter's ink is wider than its advance
    at = layout.ADVANCE - english.BASE
    assert [exe[at + ord(c)] for c in "il mW0"] == [layout.advance(c) for c in "il mW0"] == [2, 2, 3, 6, 7, 6]


def test_wrap_and_limits():
    page = "Kamiya: " + "word " * 60
    assert any("lines" in p for p in layout.problems(page, "dialogue"))
    assert not layout.problems("Kamiya: Hi!{k}{n}Kamiya: Bye!", "dialogue")
    assert layout.problems("x" * 60, "choice4") and layout.problems("a{k}{n}b", "reply")
    lines, = layout.wrap("So today I write.{n}Second paragraph.", "diary")
    assert lines == ["   So today I write.", "   Second paragraph."]
    assert layout.render("A.{k}{n}.{n}.{n}.{k}{n}B.", "dialogue").count("{k}{n}") == 2


def test_encoding():
    assert english.encode_message("{x00}: 1/2{k}{n}Yes.", "dialogue") == b"/x00: 1\x7f2/k/nYes."
    assert english.full_width("m [emu]") == "ｍ\u3000［ｅｍｕ］"
    with pytest.raises(ValueError):
        english.full_width("x" * 33)


def test_rules():
    row = {"box": "dialogue", "jp": "神谷「センパイ、{n}　　　{x00}君？{k}{n}神谷「うん。"}
    assert scriptfmt.clean(row["jp"], "dialogue") == "神谷「センパイ、{x00}君？{k}{n}神谷「うん。"
    assert not scriptfmt.problems(row, "Kamiya: Senpai, {x00}-kun?{k}{n}Kamiya: Yeah.")
    assert scriptfmt.problems(row, "Senpai, {x00}-kun?")  # label lost
    assert scriptfmt.problems(row, "Kamiya: Senpai?")  # name lost
    thought = {"box": "dialogue", "jp": "{x00}（そうか。"}
    assert not scriptfmt.problems(thought, "{x00}: (I see.)")
    assert scriptfmt.problems(thought, "{x00}: I see.")


def test_script_copies_agree():
    docs = [(p.stem, json.loads(p.read_text(encoding="utf-8"))) for p in sorted((build.ROOT / "script").glob("*.json"))]
    rows = {r["id"]: r for _, entries in docs for r in entries}
    copies = scriptfmt.twins(docs)
    assert len(copies) == 895  # 230 shared slots in three banks, less the blank ones, and repeats inside a bank
    assert not [k for k, base in copies.items() if bool(rows[k]["en"]) != bool(rows[base]["en"])]
