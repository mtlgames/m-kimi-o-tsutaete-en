# Disc Layout and Archive Formats

All findings are for the Redump track-1 data dump of *m [emu]: Kimi o Tsutaete* (PS1, `SLPS-00393`, Japan, 1996-12-20) verified against `rom.sha1`.

## Prior Work & Official Localization

- **Prior fan patches / tools:** None found (**verified** via web search across Romhacking.net, GitHub, PSX Data Center).
- **Official English release:** None (Japan-only PS1 and Sega Saturn release).
- **Developer / Publisher:** Developed by Dazz / Nexus Interact; published by Nexus Interact (1996).

## Disc Structure (verified: `dumpsxiso` -> `work/disc/layout.xml` and `work/disc/tree`)

5-track mixed-mode PS1 CD-ROM:
- **Track 1 (Mode 2 / Data):** ISO-9660 filesystem (the only track patched). Contains 430 files across 19 directories.
- **Tracks 2–5 (CD-DA Audio):** `CD_CHEPS.DA` (71.9 s), `OPENING.DA` (93.3 s), `ENDING.DA` (189.8 s), `SYNC.DMY` (237.8 s), extracted by `dumpsxiso` as `CD_CHEPS.WAV`, `OPENING.WAV`, `ENDING.WAV`, `SYNC.WAV`.

### Directory Inventory (verified: full recursive scan of `work/disc/tree`)

| Directory | Files | Total Size | Contents |
|---|---:|---:|---|
| `/` (root) | 10 | 105.4 MB | `SYSTEM.CNF`, `SLPS_003.93` (PS-X EXE, 651,264 B), `COMMON.BDP`, `SYSTEM.BDP`, `SIG.BDP`, `license_data.dat`, 4× CD-DA `.WAV` |
| `EVENT/` | 8 | 984 KB | `EVENT1.BDP`–`EVENT4.BDP` (binary event tables), `MESS01.BDP`–`MESS04.BDP` (Shift-JIS dialogue text, 1 per heroine route) |
| `DIARY00/` | 16 | 1.43 MB | UI/menu/opening/profile BDP archives (`BAIT00`, `DATE00`, `DIARY00`, `ENTRY`, `ICON01`, `ITEM00`, `OPENING`, `PAPER`, `POLPOL1`–`4`, `SCH00`, `SL_MG`, `SYSTEM`) + `M_ICON.TIM` |
| `MG00/` | 5 | 79 KB | `MG00.BDP`–`MG04.BDP` (chibi character sprite sheets for minigame/map) |
| `MTP13/` | 1 | 8.6 KB | `MTP13.BDP` (diary reply / date invitation button sprites) |
| `BG00/`–`BG04/` | 104 | 15.9 MB | 104 background BDP archives (103× 16bpp 320×240 TIM + 1× 8bpp `BG00.BDP`) |
| `GIRL00/`–`GIRL09/` | 251 | 12.0 MB | 251 character sprite / event CG BDP archives (237× 320×240, 13× 320×480 scrolling CGs, 1× 321×240 `A03_24`) |
| `SND/` | 6 | 1.28 MB | Sound banks: `SND00.BDP` (VAB headers + SEQ music), `VB00`–`03.BDP` & `SIGVB.BDP` (SPU ADPCM sample data) |
| `XA/` | 18 | 149.2 MB | `AD01_00.STR`–`AD06_00.STR`: 63,888 Mode 2 Form 2 sectors |

### FMV / Video Check (verified)

- **Zero FMV video files on disc.** Every sector of all 18 `XA/*.STR` files (63,888 sectors total) was checked for Mode 2 video submode bit `0x02`: **0 video sectors** (`submodes` are only `0x00`, `0x64`, `0x80`, `0xe4`, i.e., pure interleaved XA-ADPCM voice/audio).
- Note: `SLPS_003.93` contains unused leftover strings `\OPMOV00.STR;1`, `\OPEN.STR;1`, `\PTOPA.STR;1` at `0x80010000`, but no `.STR` video files exist on the disc; the actual opening plays animated TIM stills from `DIARY00/OPENING.BDP` synced to `OPENING.DA`.

## `.BDP` Container Format (verified across all 393/393 `.BDP` files + EXE `0x8002CCC0`)

Every `.BDP` file on the disc uses the same uncompressed container format with a 16-bit checksum validated at load time by `SLPS_003.93` (`0x8002CCC0` -> `0x8002CC08`; on mismatch prints `BDP SUM failed.` at `0x800133C0` and aborts load):

```text
Offset  Size  Type   Field
0x00    4     u32    Magic: 0x000010F0 (low byte 0xF0, second byte 0x10 = checksummed variant)
0x04    4     u32    Checksum word: ((~lo & 0xFFFF) << 16) | lo
                       where lo = (sum(file[0:4]) + sum(file[8:])) & 0xFFFF
0x08    4     u32    Table size in bytes = 8 + count * 8  (data_start = 8 + table_size = 16 + count * 8)
0x0C    4     u32    Entry count (N)
0x10    8*N   entry  N entries of (offset_from_data_start: u32, size: u32)
data_start..  bytes  Each payload is followed by 0–3 zero bytes to align the next entry or EOF to 4 bytes.
```

- **Verification:** `tools/bdp.py` rebuilds the offsets, padding and checksum of all 393 archives byte for byte. Of 660 entries, 49 follow an inter-entry gap of 1–3 zero bytes. Each size excludes the padding.
- **Dynamic loading (`0x8002CE0C` -> `0x8002D46C`):** Files are looked up via `CdSearchFile`, dynamically `malloc`'d to their sector-rounded size on the PS1 heap, read from CD, and opened with `bdp_open` (`0x8002CCC0`). No hardcoded BDP file sizes restrict `MESS01-04.BDP` growth beyond available heap RAM.

## `0xF1` LZ Compression (verified on 313/313 blocks + EXE `0x80037DA4` / `0x80037E2C`)

Individual entries inside `.BDP` archives may be compressed with a custom LZSS variant identified by magic `0x000000F1`:

```text
Offset  Size  Type   Field
0x00    4     u32    Magic (low byte == 0xF1; all disc blocks use 0x000000F1)
0x04    4     u32    Uncompressed size in bytes (out_sz)
0x08    ...   bytes  Compressed stream
```

### Decompression Algorithm (`0x80037E2C`)

Loop while `len(out) < out_sz`:
1. Read 2 bytes big-endian: `flags = (src[p] << 8) | src[p+1]; p += 2`.
2. For each of 16 bits from MSB (`0x8000`) down to LSB (breaking immediately when `len(out) == out_sz`):
   - **Bit == 0:** Copy 1 literal byte `src[p++]` to `out`.
   - **Bit == 1:** Back-reference:
     - Read `b1 = src[p++]`, `b2 = src[p++]`.
     - `length = (b1 & 0x7F) + 4` (range 4..131).
     - If `(b1 & 0x80) == 0`: `dist = (b2 + 1) & 0xFFFF` (short distance, 1..256).
     - If `(b1 & 0x80) != 0`: read `b3 = src[p++]`; `dist = ((((b2 << 8) + 0x100) | b3) + 1) & 0xFFFF` (long distance, 257..65536).
     - Copy `min(length, out_sz - len(out))` bytes one at a time from `out[len(out) - dist]` (overlapping RLE supported).

- **Verification:** Tested against all 313 `0xF1` entries across the entire disc: **313/313 decompressed with 0 errors and 0 trailing input bytes**.
- **Repacking:** `bdp.unpack` and `bdp.pack` work on stored entries. Only call `bdp.compress` on edited F1 payloads. The encoder searches up to the largest observed distance (16,639 bytes) and uses greedy matches. The disc sometimes uses shorter matches or different distances. `tests/test_identity.py` checks that recompression preserves every decoded payload.
- **Contents of all 313 compressed entries:** 297× PS1 TIM (`0x00000010`), 15× PS1 SEQ (`pQES`), 1× PS1 PXL (`0x00000012` in `SIG.BDP[2]`). **Zero compressed text exists on the disc.**

## Inner BDP Payload Types (verified across all 393 BDPs)

Only 11 distinct 4-byte signatures exist across every BDP entry on the disc:
- `10 00 00 00` (122 raw + 297 compressed = 419 entries, plus standalone `DIARY00/M_ICON.TIM`): Standard PS1 **TIM** image.
- `11 00 00 00` (1 entry, `SIG.BDP[1]`): PS1 **CLT** standalone 256-color CLUT.
- `12 00 00 00` (1 compressed entry, `SIG.BDP[2]`): PS1 **PXL** standalone 8bpp 256×256 pixel image (pairs with `SIG.BDP[1]` for the Nexus Interact boot logo).
- `21 03 00 40` / `21 03 01 00` / `21 03 01 40` (199 entries total): Sprite/animation layout descriptors (header `0x0321`, flags, frame counts, and per-sprite `(u, v, x, y, clut, tpage, w, h)` records referencing the accompanying TIM). Verified zero text inside all 199 entries.
- `40 4D 45 53` (`@MES`, 4 entries): `EVENT/MESS01.BDP`–`MESS04.BDP` plain-text Shift-JIS message banks.
- `40 08 00 00` (4 entries): `EVENT/EVENT1.BDP`–`EVENT4.BDP` binary event scripts (484-entry `u32` offset table of `0x790` bytes followed by event command records referencing `MESS` line IDs, BG/GIRL IDs, and flags). Verified zero embedded text.
- `70 42 41 56` (`pBAV`, 5 entries), `70 51 45 53` (`pQES`, 7 raw + 15 compressed), `00 00 00 00` (5 VB banks in `SND/`): PS1 SPU audio banks and sequences.
