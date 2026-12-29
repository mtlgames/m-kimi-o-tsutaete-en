# Executable (`SLPS_003.93`), Memory Map, Font Engine, and Debug Leads

All addresses are RAM virtual addresses for `SLPS_003.93` (file offset = `VA - 0x8000F800`, since the 2048-byte PS-X EXE header precedes the payload loaded at `0x80010000`).

## PS-X EXE Header & Memory Map (verified: EXE header + entry disassembly `0x8003A8E0`)

| Property | Value | Notes |
|---|---|---|
| Load address (`t_addr`) | `0x80010000` | File size `0x9F000` (651,264 B); `t_size = 0x9E800` |
| Loaded end | `0x800AE800` | No overlays on disc (single monolithic EXE) |
| Entry point (`pc0`) | `0x8003A8E0` | Calls `InitHeap3` (`0x8006835C`), then `main()` at `0x80014D2C` |
| Global pointer (`$gp`) | `0x800AD898` | Set at `0x8003A960` (`lui 0x800b; addiu -0x2768`) |
| Stack (`$sp`) | `0x801FFF00` (`SYSTEM.CNF`) / `0x801FFFF0` (header) | Stack reserve `0x8000` at `0x80094E6C` |
| BSS clear range | `0x800AE124`..`0x800D057C` | Zeroed at `0x8003A8E0..0x8003A900` |
| Heap start | `0x800D0580` | Dynamic `malloc` (`0x8006739C`) / `free` (`0x8006803C`) |

### EXE Section Breakdown (verified)

| RAM Range | File Offset | Contents |
|---|---|---|
| `0x80010000`..`0x80013680` | `0x00800`..`0x03E80` | Game `.rodata`: filenames, menus, jobs, items, credits, memory card messages, name-entry prompts, format strings, slash-code jump table (`0x80013508`) |
| `0x80013680`..`0x80014D2C` | `0x03E80`..`0x0552C` | Sony PS1 SDK `.rodata` (PsyQ 1995-11/12: `intr.c`, `bios.c`, `sys.c`, `libgpu`, `libcd`, `libspu`) |
| `0x80014D2C`..`0x8006846C` | `0x0552C`..`0x58C6C` | `.text`: game code (`0x80014D2C`..~`0x8003B000`) + PsyQ SDK libraries |
| `0x8006846C`..`0x8006DE24` | `0x58C6C`..`0x5E624` | `.data`: string pointer tables, credits table, file tables, memory card title (`0x8006CF74`), name-entry grid pointers |
| `0x8006DE24`..`0x80093938` | `0x5E624`..`0x84138` | Embedded 1bpp bitmap font tables (154,388 B total) |
| `0x80093938`..`0x800AD898` | `0x84138`..`0x9E098` | Font lookup tables (`0x80093A68`, `0x80093EBC`) and initialized game/SDK `.data` |
| `0x800AD898`..`0x800AE124` | `0x9E098`..`0x9E924` | `.sdata` (`$gp`-relative): short strings (≤8 B: stats, items, days, locations, kana/alpha/digit grid, control literals) |
| `0x800AE124`..`0x800AE800` | `0x9E924`..`0x9F000` | Zero tail (overlaps BSS start — **live variables**, 273 code refs; **NOT** free space) |

## Free Space Candidates (for Phase 5+ hooks and relocated EXE strings)

- **Warning on zero runs (verified):** The large zero runs at `0x80094524..0x80094939`, `0x80094E73..0x80095ee0`, and `0x800AE0F4..0x800AE800` all have direct code references (23–273 refs each) and are live zero-initialized globals/BSS. `0x8006B58A..0x8006CAF8` (5,486 B) has 0 direct refs, but immediately follows four `0x500`-byte tables (`0x8006A258..0x8006B589`) and may be unused tail slots of an indexed array — treat as **guess**, do not use without a write-watch proof.
- **Primary candidate — Unused Embedded Level-2 Kanji Font (`0x800815E4`..`0x80093938`, 74,580 B):** **guess** (strong candidate, verify with trap-fill + full tour in Phase 5). Only reached by `0x80030254` when rendering Shift-JIS codes `>= 0x989F` (JIS Level-2 kanji). An English build renders zero Level-2 kanji, leaving 74 KB inside the loaded EXE image with zero BSS/heap shift.
- **Secondary candidate — Unused Embedded Level-1 Kanji Font (`0x80071714`..`0x800815E4`, 65,232 B):** same mechanism (`0x8003022C`, Shift-JIS `0x889F..0x9872`), another 65 KB if ever needed.
- **Dynamic files (`EVENT/MESS01-04.BDP`):** Loaded via `CdSearchFile` + `malloc` (`0x8002D46C`) with no hardcoded size cap — dialogue text can expand freely in place inside the `.BDP` archives.

## Font & Text Rendering Architecture (verified: disassembly `0x8002FECC..0x800315A0`)

### Embedded Font Tables (verified: bitmaps rendered and matched to glyph code)

Every text window initializes `height = 11` (`0x3C($s0) = 0x0B`) and half-width space `0x3A($s0) = 6` at `0x80031094..0x800310AC`. The font-size setter `0x80030AC4` (which supports `15` via PS1 BIOS `Krom2RawAdd` `B0:51` at `0x8006809C`) has **0 callers** in the EXE, and SDK `KanjiFntPrint` (`0x800639A0`) has **0 callers**. All rendered text in the game uses the embedded 11px font via `0x80030518`:

| RAM Address | Size (B) | Stride | Glyphs | Contents |
|---|---:|---:|---:|---|
| `0x8006DE24`..`0x8006EA0B` | 3,048 | 11 B/glyph (1 B/row, 6×11 ink in 8px) | 277 | **Half-width 1-byte ASCII (`!`..`~`, idx 0..93) + half-width kana/symbols** (verified by rendering `'!'`, `'0'`, `'A'`, `'Z'`, `'a'`, `'z'`) |
| `0x8006EA0C`..`0x80071713` | 11,528 | 22 B/glyph (2 B/row, 11×11) | 524 | Full-width Shift-JIS non-kanji (`0x8140..0x84BE`) |
| `0x80071714`..`0x800815E3` | 65,232 | 22 B/glyph | 2,965 | Full-width Shift-JIS Level-1 kanji (`0x889F..`) |
| `0x800815E4`..`0x80093937` | 74,580 | 22 B/glyph | 3,390 | Full-width Shift-JIS Level-2 kanji (`0x989F..`) |

Supporting lookup tables:
- `0x80093EBC`: Half-width ASCII (`0x21..0x7E`) -> full-width Shift-JIS `u16` conversion table (used when `/V` flag `0x04000000` is active).
- `0x80093A68`: Sorted 277-entry `(u16 sjis, s16 half_idx)` table binary-searched by `0x8002FECC` (used when `/Z` flag `0x08000000` is active).
- `0x800937F8` / `0x80093938`: Half-width katakana dakuten/handakuten tables (`0xDE`/`0xDF`).

### Key Text Functions (verified)

| Address | Role | Critical Details for Phase 5 |
|---|---|---|
| `0x8002FFE4` | `lookup_glyph(ctx, code, out)` | **Natively supports 1-byte half-width ASCII (`0x20..0x7E`) at 6×11 px** (`width = (height+1)/2 = 6`) when `/V` flag `0x04000000` is clear! |
| `0x80030414` | `parse_slash_cmd(ctx, ptr)` | Jump table at `0x80013508` (`'H'..'z'`): `/H`, `/K`, `/V`, `/v`, `/Z`, `/z`, `/Pxy`. |
| `0x80030518` | `draw_string(ctx, str)` | Loops over bytes (28 callers across UI & dialogue). Uses a 32-entry VRAM glyph cache (`0x68($s0)`) and advances cursor X by each cached glyph's `u8 width` (`6($v1)` at `0x80030818`) — straightforward to keep 6×11 half-width OR add proportional VWF by populating `6($v1)` from a width table! |
| `0x8001CD08` | `load_mess_bank(raw_buf)` | Validates `@MES951201`, reads `atoi(count)`, allocates `0x80C + count*4`, replaces `\r\n` with `\0\0` in place, populates pointer table. Line search cap: `0x800` (2048 B) at `0x8001CF1C`. |
| `0x8001D28C` | `expand_mess(bank, id)` | Clears 2048-byte work buffer `($s0)`, expands `/xNN` macros via function table `0x8006A258`. |
| `0x8001C8C0` | `show_dialogue(win, str, wait)` | **CRITICAL HOOK SITE:** Both typewriter loop (`0x8001C9BC..0x8001C9DC`) and instant-print loop (`0x8001CB20..0x8001CB3C`) unconditionally copy **2 bytes at a time** for any non-`/` character! Must be patched in Phase 5 to check Shift-JIS lead bytes (`0x81..0x9F`, `0xE0..0xFC`) and copy 1 byte for ASCII, otherwise odd-length ASCII strings will swallow `/` or `\0`. Also note: typewriter uses 3 fixed 128-byte line buffers (`s2+0x00`, `s2+0x80`, `s2+0x100`) drawn by `0x8001CC88` at Y = 0, 16, 32. |

## Debug Tool & State Leads (for Phase 2)

| Address | Role | State |
|---|---|---|
| `0x800C2FD0` | Player struct: `+0x00` surname (`char[10]`?), `+0x0A` given name, `+0x14` month (`u8`, clamped 1..12 at `0x8001D3BC`), `+0x15` day (`u8`, clamped 1..31 at `0x8001D3F4`) | **verified** (disassembly `0x8001CFB8`, `0x8001D000`, `0x8001D3BC`) |
| `0x800C35F0`..`0x800C3708` | NPC state array: `+0x00` `feeling0` (0..99), `+0x01` `Progress` (0..99), `+0x02` `humor` (0..63), `+0x03` `LastFace` (with bounds-check error prints at `0x8001DA1C..0x8001DB70`) | **verified** (disassembly `0x8001DA1C`) |
| `0x800AE32C` (`0x800B0000 - 0x1CD4`) | Active heroine route index (`0..3` -> selects `EVENT1..4.BDP` and `MESS01..04.BDP` at `0x8001F5B0`) | **verified** (disassembly `0x8001F5D4`) |
| `0x800AE154` (`0x8B4($gp)`) / `0x800AE158` (`0x8B8($gp)`) / `0x800AE15C` (`0x8BC($gp)`) | Loaded handles for `EVENT*.BDP`, `MESS*.BDP`, and parsed `@MES` bank | **verified** (disassembly `0x8001F5F4..0x8001F61C`) |
| `0x800284C0` / `0x8002854C` | Leftover debug stat overlay drawing `[優しさ:%4d]`, `[情熱:%4d]`, `[献身:%4d]`, `[現実:%4d]` and `[%4d:%4d]` at `x=240` | **verified** (disassembly `0x800284C0..0x800286A4`; check callers in Phase 2) |
| `0x8001EF84`, `0x8001F108`, `0x8001FF94`, `0x8001FFD0` | The 4 callers of `expand_mess(bank, id)` — ideal hook points for the Phase 2 string viewer and `drawlog` / `textcover`! | **verified** (`disasm.py xref`) |
