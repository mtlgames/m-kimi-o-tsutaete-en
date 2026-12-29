"""Insert the translated script into an unpacked disc tree: engine patches, proportional font, EXE and message text.

Rows without English keep their Japanese, so a pilot or a half-finished script still builds.
"""
import json
import subprocess

import bdp
import build
import gfx
import layout
import marker

VWF = build.ROOT / "tools/vwf.asm"
BASE = 0x8000F800


def encode_message(text, box):
    """{n} {k} {x00} -> /n /k /x00. A literal slash travels as DEL, which english.asm turns back into '/'."""
    out = (layout.render(text, box).replace("/", "\x7f").replace("{n}", "/n").replace("{k}", "/k")
           .replace("{x00}", "/x00").replace("{tab}", "\t"))
    if "{" in out:
        raise ValueError(f"unknown code in {text!r}")
    raw = out.encode("ascii")
    if len(raw) + out.count("/x00") * 4 >= 2048:
        raise ValueError(f"message over 2 KB: {text[:60]!r}")
    return raw


def full_width(text):
    """The memory card manager of the console shows a save's title in full-width Shift-JIS only."""
    out = "".join("\u3000" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in text)
    if len(out) > 32:
        raise ValueError(f"save title over 32 characters: {text!r}")
    return out


def patch_tree(tree, script=build.ROOT / "script"):
    path = tree / "SLPS_003.93"
    for asm in (marker.ASM, VWF):
        subprocess.run([marker.ARMIPS, asm, "-erroronwarning"], cwd=tree, check=True)
    exe = bytearray(path.read_bytes())
    layout.justify(exe, BASE)
    cursor, done = marker.POOL, 0
    for r in json.loads((script / "exe.json").read_text(encoding="utf-8")):
        if r["en"]:
            text = full_width(r["en"]) if r["box"] == "card_title" else r["en"].replace("/", "\x7f")
            cursor = marker.relocate(exe, r, text.encode("cp932"), cursor)
            done += 1
    path.write_bytes(exe)
    print(f"EXE: {done} strings, relocated {cursor - marker.POOL} bytes")
    gfx.patch_tree(tree)
    for route in range(1, 5):
        bank = f"MESS0{route}"
        path = tree / "EVENT" / f"{bank}.BDP"
        payload, = bdp.unpack(path.read_bytes())
        lines = payload.split(b"\r\n")
        rows = json.loads((script / f"{bank}.json").read_text(encoding="utf-8"))
        for r in rows:
            if r["en"]:
                lines[2 + r["slot"]] = encode_message(r["en"], r["box"])
        path.write_bytes(bdp.pack([b"\r\n".join(lines)]))
        print(f"{bank}: {sum(bool(r['en']) for r in rows)}/{len(rows)} translated")
