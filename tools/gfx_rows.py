"""The redraws: ROWS[name] = ([(file, entry) ..], draw). draw(tims) edits the Tims and returns the rectangles it may touch
(one list for all, or one list per Tim). RECORDS moves sprite tiles whose English needs another cell. See docs/re/graphics.md.
"""
import random
from collections import Counter

import gfx

INK = 1


def common(values):
    return Counter(values).most_common(1)[0][0]


def erase(tim, rect, ink=(INK,)):
    """Fill the ink pixels of rect with the main colour of their row: the buttons shade from top to bottom only."""
    x, y, w, h = rect
    for r in range(y, y + h):
        row = tim.px[r]
        fill = common([v for v in row[x:x + w] if v not in ink])
        row[x:x + w] = [fill if v in ink else v for v in row[x:x + w]]


def write(tim, rect, text, ink=INK, bold=0, align="c", halo=None, dots=None):
    """Draw text centred in rect (which must hold it), halo colour one pixel around it. bold fills in m, M and w."""
    x, y, w, h = rect
    points, width = dots or gfx.pixels(text, bold)
    if width > w:
        raise ValueError(f"{text!r} is {width} px, the rectangle {w}")
    left = x + {"c": (w - width) // 2, "l": 0, "r": w - width}[align]
    points = {(left + a, y + (h - 11) // 2 + b) for a, b in points}
    if halo is not None:
        for a, b in points:
            for c in range(max(x, a - 1), min(x + w, a + 2)):
                for d in range(max(y, b - 1), min(y + h, b + 2)):
                    tim.px[d][c] = halo
    for a, b in points:
        if not (x <= a < x + w and y <= b < y + h):
            raise ValueError(f"{text!r} leaves its rectangle")
        tim.px[b][a] = ink


def buttons(tim, table):
    for rect, text in table:
        x, y, w, h = rect
        for r in range(y, y + h):  # whole rows: 警備員 has a stray pixel that is not ink
            tim.px[r][x:x + w] = [common([v for v in tim.px[r][x:x + w] if v != INK])] * w
        write(tim, rect, text)
    return [rect for rect, _ in table]


JOBS = ("Road Work", "Security Guard", "Fast Food", "Coffee Shop", "Video Rental")
JOB_LIST = [((18, 9 + 16 * n, 100, 14), t) for n, t in enumerate(JOBS)] + [
    ((18, 101 + 24 * n, 100, 14), t) for n, t in enumerate(JOBS)]


def bait(tims):
    tim = tims[0]
    rects = buttons(tim, JOB_LIST + [
        ((146, 30, 84, 14), "Save"), ((146, 54, 84, 14), "Diary"), ((146, 78, 84, 14), "Profile"),
        ((142, 113, 92, 14), "Save"), ((142, 145, 92, 14), "Diary"), ((142, 177, 92, 14), "Profile"),
        ((146, 206, 84, 14), "Give a Gift"), ((146, 230, 84, 14), "Ask for a Date"),
        ((26, 230, 84, 14), "Return As Is")])
    cut = (26, 248, 84, 4)  # the button's bottom rows again, for the closing animation (row 247 is inside the button sprite)
    for y in range(cut[1], cut[1] + cut[3]):
        tim.px[y][26:110] = [b if a == INK or b == INK else a for a, b in zip(tim.px[y][26:110], tim.px[y - 8][26:110])]
    return rects + [cut]


def date_jobs(tims):
    return buttons(tims[0], JOB_LIST)


def compact(tim, x, y, text):
    rect = (x + 2, y + 1, 70, 14)
    erase(tim, rect)
    write(tim, rect, text)
    return rect


def date_menu(tims):
    tim = tims[0]
    big = [((4, 9, 95, 15), "Return As Is"), ((4, 41, 95, 15), "Give a Gift"), ((4, 73, 95, 15), "Ask for a Date"),
           ((4, 105, 95, 15), "Shopping"), ((4, 137, 95, 15), "Amusement Park"), ((4, 169, 95, 15), "Karaoke"),
           ((4, 201, 95, 15), "Park"), ((108, 201, 95, 15), "Art Museum")]
    rects = buttons(tim, big)
    rects += [compact(tim, *spot) for spot in (
        (104, 0, "Amusement Park"), (176, 0, "Art Museum"), (104, 16, "Movie"), (176, 16, "Concert"),
        (104, 32, "Seaside"), (176, 32, "Dinner"), (104, 48, "Aquarium"), (176, 48, "Karaoke"),
        (104, 72, "Shopping"), (104, 88, "Amusement Park"), (104, 104, "Karaoke"), (104, 120, "Park"),
        (104, 136, "Art Museum"))]
    # two list rows cut in 40 + 32 px tiles for the scrolling list; the last tile has only its upper half
    for src, dst, rows in ((120, 64, 16), (72, 96, 8)):
        for x, y, u, w, h in ((208, dst, 104, 40, 16), (208, dst + 16, 144, 32, rows)):
            erase(tim, (x, y, w, h))
            for r in range(h):
                for c in range(w):
                    if tim.px[src + r][u + c] == INK:
                        tim.px[y + r][x + c] = INK
            rects.append((x, y, w, h))
    # "10/ 6 (Sun) Date": the game prints month, day and weekday at x 114, 140 and 168
    bar = (128, 231, 92, 13)
    for r in range(bar[1], bar[1] + bar[3]):
        tim.px[r][bar[0]:bar[0] + bar[2]] = [common(tim.px[r][bar[0]:bar[0] + bar[2]])] * bar[2]
    for x, text, ink in ((128, "/", 11), (164, "(", 11), (186, ")", 11)):
        write(tim, (x, 232, 7, 11), text, ink, 0, "l")
    write(tim, (192, 232, 28, 11), "Date")
    loose = (208, 154, 40, 13)
    erase(tim, loose)
    write(tim, loose, "Date")
    return rects + [bar, loose]


# 7-row letters for the small tabs, where the text font is too tall
TINY = {"S": ".##|#..|#..|.#.|..#|..#|##.", "t": ".#.|.#.|###|.#.|.#.|.#.|..#", "a": "...|...|##.|..#|.##|#.#|.##",
        "s": "...|...|.##|#..|.#.|..#|##.", "T": "###|.#.|.#.|.#.|.#.|.#.|.#.", "r": "...|...|#.#|##.|#..|#..|#..",
        "i": "#|.|#|#|#|#|#"}


def tiny(text):
    out, x = set(), 0
    for c in text:
        rows = TINY[c].split("|")
        out |= {(x + a, b + 2) for b, row in enumerate(rows) for a, bit in enumerate(row) if bit == "#"}
        x += len(rows[0]) + 1
    return out, x - 1


def panel(tim, framed):
    """Tabs and date bar of the status panel. framed: the COMMON and DATE00 copies, whose big tabs have an inner frame
    and whose small tabs write in ink 1; the ICON01 copy writes them in 11, the colour of the tab's edge."""
    if framed:
        ink = 1
        small = [((18, 178, 24, 9), "Stats", (20, 178, 19, 9)), ((85, 202, 21, 10), "Traits", (85, 203, 21, 9))]
        big = [((88, 175, 32, 15), "Traits", 87), ((11, 199, 31, 15), "Stats", 10)]
    else:
        ink = 11
        small = [((23, 178, 25, 9), "Stats", (23, 178, 19, 9)), ((80, 202, 25, 10), "Traits", (85, 203, 21, 9))]
        big = [((87, 175, 32, 15), "Traits", None), ((9, 199, 31, 15), "Stats", None)]
    for rect, text, place in small:
        x, y, w, h = rect
        for r in range(y, y + h):
            tim.px[r][x:x + w] = [15 if v == ink and tim.px[r][x + c - 1] != 0 and not (ink == 11 and slope(tim, x + c, r))
                                  else v for c, v in enumerate(tim.px[r][x:x + w])]
        write(tim, place, text, ink, dots=tiny(text))
    for rect, text, column in big:
        x, y, w, h = rect
        for r in range(y, y + h):
            fill = 14 if column is None else tim.px[r][column]
            tim.px[r][x:x + w] = [fill if v in (1, 12, 13, 14, 15) else v for v in tim.px[r][x:x + w]]
        write(tim, (x, y + 1, w, h - 2), text, bold=1, halo=12)
    # "10/ 6 (Sun)": month at x 142, day at 167, weekday at 185 (tools/vwf.asm moves the last two)
    bar = (154, 215, 52, 11)
    for r in range(bar[1], bar[1] + bar[3]):
        fill = [v for v in tim.px[r][138:154]]
        tim.px[r][154:206] = [fill[(n + 154 - 138) % 2] for n in range(52)]
    for x, text in ((154, "/"), (181, "("), (203, ")")):
        write(tim, (x, 215, min(7, 206 - x), 11), text, 11, 0, "l")
    return [r[0] for r in small + big] + [small[1][2], bar]


def slope(tim, x, y):
    """The dark edge of a small tab, which shares the text's colour: it always borders the empty outside."""
    return any(tim.px[b][a] == 0 for a in range(x - 3, x + 4) for b in (y, y - 1))


def status(tims):
    return [panel(tim, True) for tim in tims]


LABELS = [  # x, y, w of the tile (or its pieces), text; 16 rows high
    ([(0, 16, 40)], "Stamina"), ([(0, 32, 40)], "Studies"), ([(40, 16, 32)], "Sports"), ([(40, 32, 32)], "Looks"),
    ([(0, 48, 32)], "Fiery"), ([(32, 48, 32)], "Calm"), ([(48, 112, 24)], "Kind"),
    ([(152, 112, 24), (64, 136, 8)], "Strict"), ([(216, 232, 32)], "Proud"),
    ([(56, 168, 16), (56, 184, 16)], "Realist"), ([(56, 200, 16), (112, 136, 16)], "Idealist")]


def icons(tims):
    tim = tims[0]
    rects = panel(tim, False)
    for tiles, text in LABELS + [(None, "Giving")]:
        # tile by tile: canvas x, then sheet x, y, size
        cells = ([(0, 0, 224, 208, 24, 16), (24, 0, 224, 224, 8, 8), (24, 8, 232, 224, 8, 8)] if tiles is None else
                 [(sum(t[2] for t in tiles[:n]), 0, x, y, w, 16) for n, (x, y, w) in enumerate(tiles)])
        width = max(c[0] + c[4] for c in cells)
        canvas = gfx.Tim.__new__(gfx.Tim)
        canvas.px = [[0] * width for _ in range(16)]
        write(canvas, (0, 1, width, 14), text, 13, 0, halo=1)
        for cx, cy, x, y, w, h in cells:
            for r in range(h):
                tim.px[y + r][x:x + w] = canvas.px[cy + r][cx:cx + w]
            rects.append((x, y, w, h))
    return rects


def slot(tims):
    for tim in tims:
        ink = {i for i, c in enumerate(tim.cluts[0]) if gfx.rgb(c)[1] > 84}  # white and its soft edges; the slot is blue
        for x, w in ((202, 14), (234, 14)):
            for y in (91, 123):
                fill_across(tim, (x, y, w, 13), ink.__contains__)
        write(tim, (203, 92, 8, 11), "/", align="l")
    return [(202, 91, 14, 13), (234, 91, 14, 13), (202, 123, 14, 13), (234, 123, 14, 13)]


def fill_across(tim, rect, is_ink, pal=None):
    """Replace ink pixels by a blend of the nearest clean pixels left and right."""
    x, y, w, h = rect
    for r in range(y, y + h):
        row, a = tim.px[r], x
        while a < x + w:
            if not is_ink(row[a]):
                a += 1
                continue
            b = a
            while b < x + w and is_ink(row[b]):
                b += 1
            left, right = row[a - 1], row[b]
            for n in range(a, b):
                f = (n - a + 1) / (b - a + 1)
                row[n] = (pal([(1 - f) * p + f * q for p, q in zip(pal.rgb[left], pal.rgb[right])]) if pal else
                          left if f < 0.5 else right)
            a = b


class Palette:
    def __init__(self, clut):
        self.rgb = [gfx.rgb(c) for c in clut]
        self.seen = {}

    def __call__(self, colour):
        key = tuple(round(v) for v in colour)
        if key not in self.seen:
            self.seen[key] = min(range(1, len(self.rgb)), key=lambda i: sum((a - b) ** 2 for a, b in zip(self.rgb[i], key)))
        return self.seen[key]


def title(tims):
    tim = tims[0]
    pal = Palette(tim.cluts[0])
    table = [((10, 6, 64, 14), "New Game"), ((106, 6, 64, 14), "Continue"), ((10, 46, 64, 14), "Continue"),
             ((106, 46, 64, 14), "New Game")]
    for (x, y, w, h), text in table:
        base = common([v for r in range(y + 4, y + h) for v in tim.px[r][x:x + w]])
        lum = sum(pal.rgb[base])
        ink = {i for i, c in enumerate(pal.rgb) if sum(c) > lum + 90 and min(c) > min(pal.rgb[base]) + 52}
        fill_across(tim, (x, y, w, h), ink.__contains__, pal)
        mask = gfx.text_mask(text, 15, w - 4)
        left, top = x + (w - mask.width) // 2, y + h // 2 - mask.height // 2 + 1
        for b in range(mask.height):
            for a in range(mask.width):
                f = min(1, mask.getpixel((a, b)) / 215)
                if f > 0.12 and y <= top + b < y + h:
                    old = pal.rgb[tim.px[top + b][left + a]]
                    tim.px[top + b][left + a] = pal([(1 - f) * o + f * 255 for o in old])
    return [rect for rect, _ in table]


def tabs(tims):
    """The key page tabs of the name entry: noise texture, so erased pixels take a clean pixel of the same tab."""
    tim, rng = tims[0], random.Random(1)
    table = [((23, 66, 24, 12), "ABC", 1, 2), ((23, 82, 24, 12), "ABC", 2, 1), ((82, 66, 23, 12), "123", 2, 1),
             ((82, 82, 23, 12), "123", 1, 2)]
    for (x, y, w, h), text, ink, shade in table:
        dirty = {1, 2, 3} | ({9} if ink == 2 else set())
        clean = [v for r in range(y, y + h) for v in tim.px[r][x:x + w] if v not in dirty]
        for r in range(y, y + h):
            tim.px[r][x:x + w] = [rng.choice(clean) if v in dirty else v for v in tim.px[r][x:x + w]]
        write(tim, (x, y, w, h), text, ink, 1)
    return [rect for rect, *_ in table]


def help_bar(tims):
    """The key help over the lower, empty bar's texture; the circle and cross stay."""
    tim = tims[0]
    white, dark = gfx.rgb15((255, 255, 255)), gfx.rgb15((16, 57, 24))
    rects = [(48, 176, 46, 16), (112, 176, 184, 16)]
    for x, y, w, h in rects:
        for r in range(y, y + h):
            tim.px[r][x:x + w] = tim.px[r + 24][x:x + w]
    for x, text in ((49, ": Select"), (113, ": Back"), (186, "START : Finish")):
        for colour, off in ((dark, 1), (white, 0)):
            points, _ = gfx.pixels(text, 0)
            for a, b in points:
                tim.px[179 + b + off][x + a + off] = colour
    return rects


# Profile cards: per line top, height, and per card (right limit before the hair, rows of text)
CARD = [(40, 26), (67, 14), (84, 18), (107, 18), (128, 19), (151, 18), (171, 19)]
CARDS = [
    [(146, ["Takami Kamiya"]), (147, ["Born October 2"]), (146, ["Virgo"]), (146, ["Type B"]), (146, ["Loves marimo"]),
     (147, ["Hates fusty things"]), (146, ["Tennis Club"])],
    [(138, ["Kaori Musashino"]), (134, ["Born December 10"]), (138, ["Ophiuchus"]), (145, ["Type B"]),
     (145, ["Loves oshiruko"]), (142, ["Hates sea slugs"]), (145, ["Track Club"])],
    [(141, ["Miyuki Haneda"]), (138, ["Born November 22"]), (128, ["Libra"]), (113, ["Type AB"]),
     (112, ["Loves classical", "music"]), (143, ["Hates dogs"]), (143, ["Drama Club"])],
    [(143, ["Mayumi Akasaka"]), (147, ["Born September 30"]), (132, ["Virgo"]), (105, ["Type A"]),
     (105, ["Loves strawberry", "daifuku"]), (110, ["Hates", "night shifts"]), (110, ["Astronomy", "Club"])],
]


def cards(tims):
    x0, x1 = 37, 147  # inside the red frame (x=147 is the red border); the rule at y 66 is on two cards only and stays
    old = [[row[:] for row in tim.px] for tim in tims]

    def far(a, b):
        return sum(abs(p - q) for p, q in zip(gfx.rgb(a), gfx.rgb(b)))

    # per column, darker than this is ink: from the first card's blank rows
    dark = {x: min(360, 0.74 * sorted(sum(gfx.rgb(old[0][y][x])) for y in (82, 104, 105, 126, 149, 150, 191))[3])
            for x in range(x0, x1)}
    for line, (top, height) in enumerate(CARD):
        spots = [(x, y) for y in range(top, top + height) for x in range(x0, x1)]
        inks, texts, cores = [], [], []
        for was, lines in zip(old, CARDS):
            seen = Counter(was[y][x] for x, y in spots if x < 104).most_common()
            sheet, limit = seen[0][0], lines[line][0]
            ink = next(v for v, _ in seen if gfx.rgb(v)[1] < 70)
            shade = next((v for v, _ in seen if far(v, sheet) > 110 and far(v, ink) > 110), None) if line == 0 else None
            # every ink is darker than the watermarks and the sheet's shaded borders; past the hair's edge only the
            # line's own ink counts
            core = {(x, y) for x, y in spots
                    if (x < limit and (sum(gfx.rgb(was[y][x])) < dark[x] or (gfx.rgb(was[y][x])[1] < 76 and 43 <= x < 139)))
                    or min(far(was[y][x], v) for v in (ink, shade) if v is not None) < 50}
            cores.append(core)
            texts.append(core | {(x + a, y + b) for x, y in core for a in (-1, 0, 1) for b in (-1, 0, 1)})
            inks.append((ink, shade))
        # the empty parchment: any card without text or hair at this spot, else what lies around
        paper = {}
        for x, y in spots:
            free = [was[y][x] for was, core, lines in zip(old, cores, CARDS) if x < lines[line][0]
                    and not any((x + a, y + b) in core for a in range(-2, 3) for b in range(-2, 3))]
            if free:
                paper[x, y] = common(free)
        known = dict(paper)
        for x, y in spots:
            if (x, y) not in paper:
                # Parchment shades horizontally, so search vertically along the same column before sideways.
                paper[x, y] = next(
                    known[p] for p in [
                        *(q for d in range(1, height + 1) for q in ((x, y - d), (x, y + d))),
                        *(q for d in range(1, x1 - x0) for q in ((x - d, y), (x + d, y))),
                    ] if p in known)
        for tim, was, lines, core, text, (ink, shade) in zip(tims, old, CARDS, cores, texts, inks):
            limit, rows = lines[line]
            for x, y in text & set(spots):
                v, clean = was[y][x], paper[x, y]
                # past the hair's edge a soft edge is a mix of paper and ink; anything else is hair
                if (x, y) in core or x < limit or far(v, clean) + far(v, ink) < far(clean, ink) + 24:
                    tim.px[y][x] = clean
            size = 17 if line == 0 else 12 if len(rows) > 1 else 14
            pitch = 10
            room = limit - x0 - 4
            for n, text in enumerate(rows):
                mask = gfx.text_mask(text, size, room)
                left = x0 + 2 + (min(limit, x1 - 2) - x0 - 2 - mask.width) // 2
                y = top + height // 2 - mask.height // 2 + round((n - (len(rows) - 1) / 2) * pitch)
                for colour, off in ([(shade, 2)] if shade is not None else []) + [(ink, 0)]:
                    for b in range(mask.height):
                        for a in range(mask.width):
                            f = min(1, mask.getpixel((a, b)) / 200)
                            if f > 0.1:
                                p = (left + a + off, y + b + off)
                                back = gfx.rgb(tim.px[p[1]][p[0]])
                                tim.px[p[1]][p[0]] = gfx.rgb15([(1 - f) * q + f * i for q, i in zip(back, gfx.rgb(colour))],
                                                               was[p[1]][p[0]] & 0x8000)
    return [(x0, top - 2, x1 - x0, height + 4) for top, height in CARD]


# The scoreboard photo: the upright lines between its columns, and heights of the roof's shadow and of the first cross
# line, both straight. The board climbs to the right, so columns 8 and 9 leave the picture at the top.
COLUMNS = (0, 40, 64, 90, 117, 147, 178, 212, 250, 291, 332)


def shadow(x):
    return 85 - 0.4 * x


def crossline(x):
    return 142 - 0.33 * x + 0.00003 * x * x


def sample(mask, u, v):
    x, y = u * mask.width - 0.5, v * mask.height - 0.5
    return mask.getpixel((round(x), round(y))) if 0 <= round(x) < mask.width and 0 <= round(y) < mask.height else 0


def scoreboard(tims):
    tim, rects = tims[0], []
    for n, (left, right) in enumerate(zip(COLUMNS, COLUMNS[1:])):
        cell = {(x, y) for x in range(left + (n and 3), min(right - 2, 320))
                for y in range(max(0, round(shadow(x)) + 3), round(crossline(x)) - 3)}
        white = {p for p in cell if min(gfx.rgb(tim.px[p[1]][p[0]])) > 150 or gfx.rgb(tim.px[p[1]][p[0]])[0] > 125}
        ink = {p for p in cell if any((p[0] + a, p[1] + b) in white for a in range(-2, 3) for b in range(-2, 3))}
        old = {p: gfx.rgb(tim.px[p[1]][p[0]]) for p in cell - ink}
        for x, y in ink:  # the board shades slowly: mix the nearest clean pixels of the four directions
            near = []
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for d in range(1, 60):
                    if (x + d * dx, y + d * dy) in old:
                        near.append((1 / d, old[x + d * dx, y + d * dy]))
                        break
            total = sum(w for w, _ in near)
            tim.px[y][x] = gfx.rgb15([sum(w * c[i] for w, c in near) / total for i in range(3)], tim.px[y][x] & 0x8000)
        text = str(n) if n else "TEAM"
        mask = gfx.text_mask(text, 40, 200)
        mask = mask.crop(mask.getbbox())
        a, b = (0.06, 0.9) if not n else (0.24, 0.76)
        for x, y in cell:
            f = 0
            for i in range(9):  # 3 x 3 samples a pixel
                px, py = x + (i % 3 - 1) / 3, y + (i // 3 - 1) / 3
                top, bottom = shadow(px), crossline(px)
                u, v = (px - left) / (right - left), (py - top) / (bottom - top)
                low, high = (0.3, 0.76) if not n else (0.2, 0.84)
                f += sample(mask, (u - a) / (b - a), (v - low) / (high - low)) / 255 / 9
            if f > 0.05:
                back = gfx.rgb(tim.px[y][x])
                tim.px[y][x] = gfx.rgb15([(1 - f) * c + f * w for c, w in zip(back, (238, 238, 248))], tim.px[y][x] & 0x8000)
        rects.append((min(x for x, _ in cell), min(y for _, y in cell), max(x for x, _ in cell) - min(x for x, _ in cell) + 1,
                      max(y for _, y in cell) - min(y for _, y in cell) + 1))
    return rects


def contest(tims):
    """The sign over the stage at the drama contest, 70 x 9 px and 3 px higher at its right end."""
    tim, mask = tims[0], gfx.text_mask("Drama Contest", 60, 1000)
    mask = mask.crop(mask.getbbox())
    for x in range(157, 224):
        top = 77 - (x - 155) * 3 / 70
        for y in range(round(top), round(top) + 7):
            f = sum(sample(mask, (x + (i % 6 + 0.5) / 6 - 157.5) / 66, (y + (i // 6 + 0.5) / 6 - round(top)) / 7)
                    for i in range(36)) / 255 / 36
            tim.px[y][x] = gfx.rgb15([255 - min(1, 1.5 * f) * 235] * 3, tim.px[y][x] & 0x8000)
    return [(157, 73, 67, 12)]


ROWS = {
    "scoreboard": ([("BG02/EV_00_04.BDP", 0)], scoreboard),
    "contest_sign": ([("BG03/EV_09_02.BDP", 0)], contest),
    "title_buttons": ([("DIARY00/OPENING.BDP", 35)], title),
    "entry_help": ([("DIARY00/ENTRY.BDP", 6)], help_bar),
    "entry_tabs": ([("DIARY00/ENTRY.BDP", 7)], tabs),
    "status_panel": ([("COMMON.BDP", 4), ("DIARY00/DATE00.BDP", 2)], status),
    "stat_labels": ([("DIARY00/ICON01.BDP", 30)], icons),
    "jobs": ([("DIARY00/BAIT00.BDP", 16)], bait),
    "jobs_copy": ([("DIARY00/DATE00.BDP", 3)], date_jobs),
    "date_menu": ([("MTP13/MTP13.BDP", 8)], date_menu),
    "save_slots": ([("SYSTEM.BDP", 8), ("DIARY00/SYSTEM.BDP", 8)], slot),
    "profile_cards": ([(f"DIARY00/POLPOL{n}.BDP", 1) for n in (1, 2, 3, 4)], cards),
}

# (file, entry): [(offset, original bytes, new bytes)]: u, v, x, y at +0 and the width at +8 of a sprite record
RECORDS = {
    ("DIARY00/ICON01.BDP", 22): [
        (280, "001026b9", "001022b9"), (288, "2000", "2800"),   # Stamina, 40 px wide
        (300, "201026c8", "002022c8"), (308, "2000", "2800"),   # Studies
        (320, "0020a8b9", "2810a8b9"),                          # Sports
        (340, "2020a8c8", "2820a8c8")],                         # Looks
    ("DIARY00/ICON01.BDP", 25): [
        (340, "40882bb9", "48682bb9"),                          # Kind needs no second tile: an empty cell
        (400, "7088feca", "7088ffca")],                         # Idealist: its tiles overlapped by one pixel
}
