"""The dump listing names the one supported data track."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_rom_sha1_lists_the_data_track():
    rows = [r for r in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if r and not r.startswith("#")]
    assert len(rows) == 1
    assert re.fullmatch(r"[0-9a-f]{40}  rom/m \[emu\] - Kimi o Tsutaete \(Japan\) \(Track 1\)\.bin", rows[0])
