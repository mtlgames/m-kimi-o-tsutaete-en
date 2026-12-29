"""Every event of the game record by record, read from the event scripts (EVENT1-4.BDP) into docs/re/branches.tsv.

    python -X utf8 tools/branches.py           check the table against the unpacked disc
    python -X utf8 tools/branches.py --write   write it again

A route's file starts with 484 record offsets, one per event number. A record holds the offset of the next one at +0x0C
(0 ends the event). A choice (type 1) has up to four options; a line (type 0) has 20 slots, five per option: the engine
(0x8001ECEC) shows slot 5 * option picked last + level, where the measure at +0x08 gives the level (0x8001E2A0). Before
the first choice the option is 0. Message 0 shows nothing. A diary day is three events in a row, from number 174: entry,
replies, response (0x8001FFFC, 0x80020308); the table joins them. See docs/re/text.md.

The table, one row per record, in play order: event (route and offset of its first record), record offset, kind,
measure, then per option its message, for a line the five slots joined by `/`; `0` shows nothing, `.` is an option the
choice doesn't have. A line no choice comes before has only the first option.
"""
import sys
from collections import namedtuple
from struct import unpack_from

import bdp
from build import ROOT

TABLE = ROOT / "docs/re/branches.tsv"
TREE = ROOT / "work/disc/tree"
EVENTS = 484
LINE, CHOICE = 0, 1
AFFECTION = "affection under 40", "affection 40 to 74", "affection 75 or more"
# measure -> what picks each slot, None for a slot it never picks, like all after the last (jump table 0x80012020)
MEASURES = {
    0: AFFECTION, 2: AFFECTION, 3: AFFECTION[::-1], 1: ("affection under 50", "affection 50 or more"),
    10: ("progress under 34", "progress 34 to 67", "progress 68 or more"),
    50: ("academics under 34", "academics 34 to 67", "academics 68 or more"),
    60: ("athletics under 34", "athletics 34 to 67", "athletics 68 or more"),
    70: ("stamina under 34", "stamina 34 to 67", "stamina 68 or more"),
    210: ("affection under 60", "affection 60 or more"), 211: (None, "always"),
    212: ("academics under 40", "academics 40 or more"), 214: ("chance 1 of 3", "chance 2 of 3", "chance 3 of 3"),
    216: ("academics under 80", "academics 80 or more"), 217: ("academics under 70", "academics 70 or more"),
    218: ("academics under 20", "academics 20 to 39", "academics 40 to 59", "academics 60 or more"),
    219: ("academics under 40", "academics 40 to 69", "academics 70 or more"),
    30: ("always",), -1: ("always",),
}

# options: {option index: its message ids, "" for none}: one for a choice, five for a line
Record = namedtuple("Record", "event offset kind measure options")


def walk(data, start, event, name, response=None):
    """The records of the event at `start`; response: the record that answers a choice of diary replies."""
    at, picks, out = start, [0], []
    while at:
        kind, measure = (unpack_from("<h", data, at + i)[0] for i in (0, 8))
        if kind == CHOICE:
            options = [unpack_from("<h", data, at + 22 + 8 * n)[0] for n in range(4)]
            picks = [n for n in range(4) if options[n] > 0]
            out.append(Record(event, at, "choice", "", {n: (name(options[n]),) for n in picks}))
        elif kind == LINE:
            if measure not in MEASURES:
                raise ValueError(f"{event}: unknown measure {measure} at {at:05x}")
            out.append(Record(event, at, "line", measure, {
                n: tuple(name(unpack_from("<h", data, at + 18 + 8 * (5 * n + i))[0]) for i in range(5)) for n in picks}))
        else:  # type 2: a last picture without text; it has no next offset
            break
        following, = unpack_from("<I", data, at + 12)
        at, response = (response, None) if kind == CHOICE and not following and response else (following, response)
    return out


def bank(route, data, every):
    """The events of one route in file order. every: batches.index(), whose boxes tell replies and responses."""
    def name(m):
        return f"m{route}_{m:04d}" if m > 0 else ""

    def box(at):
        """The box of a record's first message."""
        kind, = unpack_from("<h", data, at)
        return every.get(name(unpack_from("<h", data, at + {LINE: 18, CHOICE: 22}[kind])[0]), {}).get("box")

    starts = unpack_from(f"<{EVENTS}I", data)
    out, used = {}, set()
    for entry, at, response in zip(starts, starts[1:], starts[2:]):
        if (box(entry), box(at), box(response)) == ("diary", "reply", "response"):
            event = f"m{route}:{entry:05x}"
            out[entry] = walk(data, entry, event, name) + walk(data, at, event, name, response)
            used |= {at, response}
    for at in starts:
        if at not in out and at not in used:
            out[at] = walk(data, at, f"m{route}:{at:05x}", name)
    return [out[at] for at in sorted(out) if out[at]]


def table(every):
    """The table's text from the disc; every: batches.index()."""
    lines = []
    for route in range(1, 5):
        data, = bdp.unpack((TREE / f"EVENT/EVENT{route}.BDP").read_bytes())
        for r in (r for event in bank(route, data, every) for r in event):
            cells = ["/".join(m or "0" for m in r.options[n]) if n in r.options else "." for n in range(4)]
            measure = "." if r.kind == "choice" else str(r.measure)
            lines.append("\t".join([r.event, f"{r.offset:05x}", r.kind, measure, *cells]) + "\n")
    return "".join(lines)


def read():
    """[[Record]]: the table's events, each with its records in play order."""
    out = {}
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        event, offset, kind, measure, *cells = line.split("\t")
        options = {n: tuple("" if m == "0" else m for m in cell.split("/")) for n, cell in enumerate(cells) if cell != "."}
        out.setdefault(event, []).append(
            Record(event, int(offset, 16), kind, "" if measure == "." else int(measure), options))
    return list(out.values())


def main():
    from batches import index  # batches imports this module
    new = table(index())
    if "--write" in sys.argv[1:]:
        TABLE.write_text(new, encoding="utf-8", newline="\n")
    same = TABLE.is_file() and TABLE.read_text(encoding="utf-8") == new
    events = {row.split("\t")[0] for row in new.splitlines()}
    print(f"{TABLE.name}: {len(events)} events, {new.count(chr(10))} records, "
          + ("as on the disc" if same else "DIFFERS from the disc"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
