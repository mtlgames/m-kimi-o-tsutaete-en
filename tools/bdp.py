"""Checksummed BDP archives and their optional F1 compression. See docs/re/disc-and-formats.md."""
from struct import Struct

HEADER = Struct("<4I")
PAIR = Struct("<2I")
MAGIC = 0x10F0
F1 = b"\xf1\0\0\0"


def checksum(data: bytes | bytearray) -> int:
    lo = (sum(data[:4]) + sum(memoryview(data)[8:])) & 0xFFFF
    return lo | ((lo ^ 0xFFFF) << 16)


def unpack(data: bytes) -> list[bytes]:
    """Return stored entries in order. Leave compressed entries intact."""
    magic, check, size, count = HEADER.unpack_from(data)
    start = 8 + size
    if magic != MAGIC or start != HEADER.size + count * PAIR.size or start > len(data):
        raise ValueError("invalid BDP header")
    if check != checksum(data):
        raise ValueError("BDP checksum mismatch")
    entries = []
    for offset, length in PAIR.iter_unpack(data[HEADER.size:start]):
        pos = start + offset
        if pos + length > len(data):
            raise ValueError("entry outside BDP")
        entries.append(data[pos:pos + length])
    return entries


def pack(entries: list[bytes]) -> bytes:
    """Rebuild the offset table and checksum, aligning each entry to four bytes."""
    start = HEADER.size + len(entries) * PAIR.size
    data = bytearray(start)
    HEADER.pack_into(data, 0, MAGIC, 0, start - 8, len(entries))
    for i, entry in enumerate(entries):
        PAIR.pack_into(data, HEADER.size + i * PAIR.size, len(data) - start, len(entry))
        data.extend(entry)
        data.extend(bytes(-len(data) % 4))
    PAIR.pack_into(data, 0, MAGIC, checksum(data))
    return bytes(data)


def decompress(data: bytes) -> bytes:
    magic, size = PAIR.unpack_from(data)
    if magic != 0xF1:
        raise ValueError("invalid F1 header")
    out = bytearray()
    p = PAIR.size
    while len(out) < size:
        flags = (data[p] << 8) | data[p + 1]
        p += 2
        for bit in range(15, -1, -1):
            if len(out) == size:
                break
            if flags & (1 << bit):
                code, offset = data[p], data[p + 1]
                p += 2
                if code & 0x80:
                    offset = ((offset + 1) << 8) | data[p]
                    p += 1
                distance = offset + 1
                if distance > len(out):
                    raise ValueError("F1 reference before start")
                length = min((code & 0x7F) + 4, size - len(out))
                # Overlapping matches repeat the available prefix.
                start = len(out) - distance
                chunk = out[start:start + length]
                if length > distance:
                    chunk = (chunk * ((length + distance - 1) // distance))[:length]
                out.extend(chunk)
            else:
                out.append(data[p])
                p += 1
    if p != len(data):
        raise ValueError("trailing bytes in F1 stream")
    return bytes(out)


# Stay within the largest distance observed on disc, including for long references.
WINDOW = 16639
MAX_MATCH = 131


def compress(data: bytes) -> bytes:
    """Greedy F1 encoder for edited payloads. Keep unedited entries in stored form."""
    out = bytearray(PAIR.pack(0xF1, len(data)))
    # Link occurrences of each four-byte prefix, newest first. Include matches
    # starting inside earlier references, and allow overlap with the input.
    latest = {}
    previous = [-1] * len(data)
    for pos in range(len(data) - 3):
        key = data[pos:pos + 4]
        previous[pos] = latest.get(key, -1)
        latest[key] = pos

    pos = 0
    while pos < len(data):
        group = len(out)
        out.extend(b"\0\0")
        flags = 0
        for bit in range(15, -1, -1):
            if pos == len(data):
                break
            candidate = previous[pos]
            limit = max(0, pos - WINDOW)
            if candidate < limit:
                out.append(data[pos])
                pos += 1
                continue

            distance = pos - candidate
            length = 3
            maximum = min(MAX_MATCH, len(data) - pos)
            # Bound the work on common prefixes such as runs of blank pixels.
            for _ in range(64):
                if (data[candidate + length] == data[pos + length]
                        and data[candidate:candidate + length] == data[pos:pos + length]):
                    distance = pos - candidate
                    length += 1
                    while length < maximum and data[candidate + length] == data[pos + length]:
                        length += 1
                    if length == maximum:
                        break
                candidate = previous[candidate]
                if candidate < limit:
                    break

            flags |= 1 << bit
            if distance <= 256:
                out.extend((length - 4, distance - 1))
            else:
                out.append(0x80 | (length - 4))
                out.extend((distance - 257).to_bytes(2, "big"))
            pos += length
        out[group:group + 2] = flags.to_bytes(2, "big")
    return bytes(out)
