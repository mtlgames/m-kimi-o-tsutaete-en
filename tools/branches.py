"""Which lines follow each choice, read from the event scripts (EVENT1-4.BDP) into docs/re/branches.tsv.

    python -X utf8 tools/branches.py           check the table against the unpacked disc
    python -X utf8 tools/branches.py --write   write it again

A choice record (opcode 1, marker.choices) and a message node (opcode 0) both hold the offset of the next record at
+0x0C. A node has 20 (portrait, message) slots at +0x10: five per option, so option N reads slots 5N to 5N+4 in every
node up to the next choice, and the five hold versions of one line. Diary replies have no next offset: their responses
are the record right after the choice. See docs/re/text.md.

The table: first option of the choice, option, then the lines only some of the options lead to, in story order; `/`
joins the versions held by one node.
"""
import json
import sys
from struct import unpack_from

import bdp
from build import ROOT

TABLE = ROOT / "docs/re/branches.tsv"
TREE = ROOT / "work/disc/tree"
CHOICE, NODE = 48, 176  # record sizes


def follow(data, at, options, after):
    """{option: [versions per node]} for the choice record at `at`; lines every option leads to are left out."""
    out = {o: [] for o in options}
    following, = unpack_from("<I", data, at + 12)
    if not following and after:
        following = at + CHOICE
    while following and following + NODE <= len(data):
        if unpack_from("<h", data, following)[0] != 0:  # the next choice, or the end of the event
            break
        slots = [unpack_from("<h", data, following + 18 + 8 * i)[0] for i in range(20)]
        leads = [[m for m in dict.fromkeys(slots[5 * n:5 * n + 5]) if m > 0 and m not in options]
                 for n in range(len(options))]
        for option, lines in zip(options, leads):
            if only := [m for m in lines if not all(m in other for other in leads)]:
                out[option].append(only)
        following, = unpack_from("<I", data, following + 12)
    return out


def bank(route, data, box):
    """[(first option, option, nodes)] of one route; choice records that share an option are one choice."""
    found, groups = {}, []
    for at in range(0x840, len(data) - CHOICE + 1, 16):
        v = unpack_from("<24h", data, at)
        if v[0] != 1 or v[5] or v[8] != -1 or v[12] != -1 or min(v[11], v[15]) <= 0:
            continue
        options = [m for m in v[11::4] if m > 0]
        for option, nodes in follow(data, at, options, box[options[0]] == "reply").items():
            have = found.setdefault(option, [])
            for node in nodes:  # a node that repeats a line of an earlier record's node holds more versions of it
                same = next((h for h in have if set(h) & set(node)), None)
                if same is None:
                    have.append(node)
                else:
                    same += [m for m in node if m not in same]
        joined = set(options).union(*(g for g in groups if g & set(options)))
        groups = [g for g in groups if not g & joined] + [joined]
    name = f"m{route}_{{:04d}}".format
    return [(name(min(g)), name(o), [[name(m) for m in node] for node in found[o]])
            for g in sorted(groups, key=min) for o in sorted(g)]


def table():
    lines = []
    for route in range(1, 5):
        data, = bdp.unpack((TREE / f"EVENT/EVENT{route}.BDP").read_bytes())
        doc = json.loads((ROOT / f"script/MESS0{route}.json").read_text(encoding="utf-8"))
        box = {e["slot"]: e["box"] for e in (doc["entries"] if isinstance(doc, dict) else doc)}
        lines += [f"{first}\t{option}\t{' '.join('/'.join(node) for node in nodes) or '-'}\n"
                  for first, option, nodes in bank(route, data, box)]
    return "".join(lines)


def read():
    """{option: (first option of its choice, [versions per node])} from the table."""
    out = {}
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        first, option, nodes = line.split("\t")
        out[option] = (first, [node.split("/") for node in nodes.split()] if nodes != "-" else [])
    return out


def main():
    new = table()
    if "--write" in sys.argv[1:]:
        TABLE.write_text(new, encoding="utf-8", newline="\n")
    same = TABLE.is_file() and TABLE.read_text(encoding="utf-8") == new
    print(f"{TABLE.name}: {new.count(chr(10))} options, " + ("as on the disc" if same else "DIFFERS from the disc"))
    return 0 if same else 1


if __name__ == "__main__":
    sys.exit(main())
