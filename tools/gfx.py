"""Redraw the Japanese lettering in the disc's textures. The build calls patch_tree(); nothing original is stored here.

    python -X utf8 tools/gfx.py preview [NAME ..]   work/gfx/<name>.png: Japanese above, English below, 2x
    python -X utf8 tools/gfx.py check               every redraw stays inside its declared rectangles

Labels on the 4-bit sheets use the game's own small letters, drawn twice one pixel apart. The title buttons and the
profile cards use Comic Neue Bold (fonts/, SIL OFL).
"""
import argparse
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import bdp
import layout

ROOT = Path(__file__).resolve().parents[1]
TREE = ROOT / "work/disc/tree"
FONT = ROOT / "fonts/ComicNeue-Bold.ttf"
BASE = 0x8000F800
CLUTS = {"entry_tabs": [1], "status_panel": [2, 3], "stat_labels": [2, 3, 8]}  # palettes worth a preview (default 0)


class Tim:
    """One TIM entry of a BDP: px[y][x] holds palette indices (4/8 bit) or 15-bit colours."""

    def __init__(self, raw):
        self.raw = bytearray(raw)
        magic, flags = struct.unpack_from("<II", raw)
        if magic != 0x10:
            raise ValueError("not a TIM")
        self.bits, pos, self.cluts = {0: 4, 1: 8, 2: 16}[flags & 7], 8, []
        if flags & 8:
            size, _, _, w, h = struct.unpack_from("<IHHHH", raw, pos)
            self.cluts = [struct.unpack_from(f"<{w}H", raw, pos + 12 + i * w * 2) for i in range(h)]
            pos += size
        _, _, _, w, self.h = struct.unpack_from("<IHHHH", raw, pos)
        self.at, self.w = pos + 12, w * 16 // self.bits
        data = raw[self.at:self.at + w * self.h * 2]
        if self.bits == 16:
            flat = struct.unpack(f"<{w * self.h}H", data)
        elif self.bits == 8:
            flat = data
        else:
            flat = [n for b in data for n in (b & 15, b >> 4)]
        self.px = [list(flat[y * self.w:(y + 1) * self.w]) for y in range(self.h)]

    def bytes(self):
        flat = [v for row in self.px for v in row]
        if self.bits == 16:
            data = struct.pack(f"<{len(flat)}H", *flat)
        elif self.bits == 8:
            data = bytes(flat)
        else:
            data = bytes(a | b << 4 for a, b in zip(flat[::2], flat[1::2]))
        self.raw[self.at:self.at + len(data)] = data
        return bytes(self.raw)

    def image(self, clut=0):
        im = Image.new("RGB", (self.w, self.h))
        pal = [rgb(c) for c in self.cluts[clut]] if self.cluts else None
        im.putdata([(pal[v] if pal else rgb(v)) for row in self.px for v in row])
        return im


def rgb(c):
    return tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10))


def rgb15(c, mask=0):
    return mask | sum((round(v * 31 / 255) & 31) << s for v, s in zip(c, (0, 5, 10)))


_letters = {}


def letters():
    """{char: (rows of bits, advance)} from the player's own disc, left-justified like the build's text font."""
    if not _letters:
        exe = bytearray((TREE_NOW[0] / "SLPS_003.93").read_bytes())
        at = layout.FONT - BASE
        if exe[at + 11 * (ord("i") - 0x21) + 1] & 0x80 == 0:  # not justified yet
            layout.justify(exe, BASE)
        for code in range(0x21, 0x7F):
            start = at + (code - 0x21) * 11
            _letters[chr(code)] = [[b >> (7 - x) & 1 for x in range(8)] for b in exe[start:start + 11]]
        _letters[" "] = [[0] * 8] * 11
    return _letters


TREE_NOW = [TREE]


def pixels(text, bold=1):
    """{(x, y)} of a one-line label and its width."""
    out, x = set(), 0
    for c in text:
        for y, row in enumerate(letters()[c]):
            out |= {(x + i + b, y) for i, bit in enumerate(row) if bit for b in range(bold + 1)}
        x += layout.advance(c) + bold * (c != " ")
    return out, max((p[0] for p in out), default=-1) + 1


def text_mask(text, size, width, stroke=0):
    """Antialiased Comic Neue label as an 'L' mask, squeezed when it is wider than width."""
    font = ImageFont.truetype(str(FONT), size * 4)
    box = font.getbbox(text, stroke_width=stroke * 4)
    big = Image.new("L", (box[2] - box[0] + 8, font.getmetrics()[0] + font.getmetrics()[1] + 8 * stroke), 0)
    ImageDraw.Draw(big).text((4 - box[0], 4 * stroke), text, font=font, fill=255, stroke_width=stroke * 4)
    w = min(round(big.width / 4), width)
    return big.resize((w, big.height // 4), Image.LANCZOS)


def redraw(tree):
    """{file: {entry: (original Tim, redrawn Tim, rects)}}"""
    from gfx_rows import ROWS  # the redraws themselves; they use the helpers above
    TREE_NOW[0] = tree
    out = {}
    for name, (files, draw) in ROWS.items():
        tims = []
        for file, entry in files:
            stored = bdp.unpack((tree / file).read_bytes())[entry]
            raw = bdp.decompress(stored) if stored[:4] == b"\xf1\0\0\0" else stored
            tims.append((file, entry, Tim(raw), Tim(raw)))
        rects = draw([new for *_, new in tims])
        for n, (file, entry, old, new) in enumerate(tims):
            out.setdefault(file, {})[entry] = (name, old, new, rects[n] if isinstance(rects[0], list) else rects)
    return out


def outside(old, new, rects):
    """Changed pixels outside the declared rectangles."""
    return [(x, y) for y in range(old.h) for x in range(old.w) if old.px[y][x] != new.px[y][x]
            and not any(a <= x < a + w and b <= y < b + h for a, b, w, h in rects)]


def patch_tree(tree):
    n = 0
    for file, entries in redraw(tree).items():
        path = tree / file
        stored = bdp.unpack(path.read_bytes())
        for entry, (name, old, new, rects) in entries.items():
            if bad := outside(old, new, rects):
                raise ValueError(f"{name}: {len(bad)} pixels changed outside its rectangles, first {bad[:3]}")
            raw = new.bytes()
            stored[entry] = bdp.compress(raw) if stored[entry][:4] == b"\xf1\0\0\0" else raw
            n += 1
        path.write_bytes(bdp.pack(stored))
    from gfx_rows import RECORDS
    for (file, entry), edits in RECORDS.items():
        path = tree / file
        stored = bdp.unpack(path.read_bytes())
        packed = stored[entry][:4] == b"\xf1\0\0\0"
        raw = bytearray(bdp.decompress(stored[entry]) if packed else stored[entry])
        for at, old, new in edits:
            old, new = bytes.fromhex(old), bytes.fromhex(new)
            if raw[at:at + len(old)] != old:
                raise ValueError(f"{file}[{entry}]+{at}: {raw[at:at + len(old)].hex()}, expected {old.hex()}")
            raw[at:at + len(new)] = new
        stored[entry] = bdp.compress(bytes(raw)) if packed else bytes(raw)
        path.write_bytes(bdp.pack(stored))
    print(f"graphics: {n} textures redrawn, {len(RECORDS)} sprite lists moved")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cmd", choices=("preview", "check"))
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    out, failed = ROOT / "work/gfx", 0
    out.mkdir(parents=True, exist_ok=True)
    for file, entries in redraw(TREE).items():
        for entry, (name, old, new, rects) in entries.items():
            if args.names and name not in args.names:
                continue
            bad = outside(old, new, rects)
            same = old.px == new.px
            failed += bool(bad) or same
            print(f"{name}: {file}[{entry}] " + (f"{len(bad)} px outside {bad[:3]}" if bad else "unchanged" if same else "ok"))
            if args.cmd == "preview":
                left, top = min(r[0] for r in rects), min(r[1] for r in rects)
                box = (left, top, max(r[0] + r[2] for r in rects), max(r[1] + r[3] for r in rects))
                for clut in CLUTS.get(name, [0]):
                    pair = [t.image(clut).crop(box) for t in (old, new)]
                    pair = [im.resize((im.width * 3, im.height * 3), 0) for im in pair]
                    sheet = Image.new("RGB", (pair[0].width * 2 + 8, pair[0].height), (255, 0, 255))
                    sheet.paste(pair[0], (0, 0))
                    sheet.paste(pair[1], (pair[0].width + 8, 0))
                    sheet.save(out / f"{name}_{Path(file).stem}_{clut}.png")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.modules["gfx"] = sys.modules["__main__"]
    sys.exit(main())
