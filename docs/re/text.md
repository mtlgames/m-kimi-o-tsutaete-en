# Text Encoding, Pointer Tables, Control Codes, and Text Ranges

## Encoding (verified: font renderer `0x8002FFE4` + decoded strings)

- **Standard Shift-JIS (CP932)** throughout both `EVENT/MESS01-04.BDP` and `SLPS_003.93`.
- **Half-width 1-byte ASCII (`0x20..0x7E`)** is natively supported by `lookup_glyph` (`0x8002FFE4`, 6×11 bitmap table at `0x8006DE24`) when `/V` is off.
- **Half-width 1-byte Katakana (`0xA0..0xDF`)** is used in a few EXE memory-card messages (`0x800127EC..0x80012818`: `ﾌｫ-ﾏｯﾄ...`) and supported natively by `0x8002FFE4`.
- **Text orientation:** Horizontal, left-to-right.
- **Dialogue quirk:** `show_dialogue` (`0x8001C8C0`) currently steps 2 bytes per glyph in both its typewriter and instant-print loops (must be patched in Phase 5 for 1-byte ASCII).
- **Non-text data verified clean:** All 199 `0x0321` sprite layouts, all 4 `EVENT1-4.BDP` script tables, and `SIG.BDP[1..2]` were scanned and contain **0** Japanese text runs. All 313 `0xF1` compressed entries are TIM/SEQ/PXL with **0** text.

## Control Codes (verified: `0x80030414`, `0x8001C8C0`, `0x8001D28C`, `ctrlbytes.py`)

### High-Level Dialogue Codes (parsed in `EVENT/MESS01-04.BDP`)

| Code | Count (all 4 files) | Function | Notes |
|---|---:|---|---|
| `\r\n` (`0D 0A`) | 5,426 | Record delimiter | Overwritten with `00 00` at load by `0x8001CD08`. Not part of string text. |
| `/n` | 16,665 | Line break | Advances to next 128-byte line slot (`+0x80`) in 3-line dialogue box (`0x8001C960`). |
| `/k` | 3,719 | Page wait & clear | Waits for confirm (`0x8001CBAC`), clears lines, then skips **2 extra bytes** (`addiu $s0, 2` at `0x8001C99C` / `0x8001CAF8`) assuming `/k/n`! Keep `/k/n` paired. |
| `/K` | 1 | Typo in `MESS01[627]` | Original JP typo for `/k` (not recognized by `0x8001C94C`, treated as low-level `/K` katakana-mode clear!). Fix to `/k` in English. |
| `/x00` | 2,930 | Player surname macro | Expanded by `0x8001CFB8` (`sprintf("%-8s", 0x800C2FD0)` + `strcat`). Watch the 8-byte padding in `%-8s` when testing English player names! |
| `/x01` | 4 | Player given name macro | Only appears in unused slot `[0]` (`"/x00/x01"`) of each file. (`0x8001D000` formats `0x800C2FDA` into stack and doesn't `strcat`.) |
| `/x02`..`/x1F` | 0 | Unused stubs | No-ops (`02..05`) or debug placeholders `[0b]`..`[--]` (`06..1F`) in table `0x8006A258`. |
| `\t` (`0x09`) | 57 | Raw tab | Leading indent on 14 routine activity lines per file (`\t  （勉強するか・・・。`) and one tab inside the MESS04 diary header. The original draws it as a stray `?` (seen on the Japanese disc, `m1_0001`); the English build leaves it out. |

### Low-Level Renderer Slash Codes (`0x80030414`, jump table `0x80013508`)

Used mainly by EXE `sprintf` format strings (e.g., `/V%d:%2.2d/v`, `/V%6d/v`, `/V%d/v`):
- `/H` (`0x8003044C`): set flag `0x02000000` (map half-width katakana to hiragana).
- `/K` (`0x80030458`): clear flag `0x02000000`.
- `/V` (`0x80030460`): set flag `0x04000000` (widen 1-byte ASCII to full-width Shift-JIS via `0x80093EBC`).
- `/v` (`0x8003046C`): clear flag `0x04000000` (back to half-width 6×11 ASCII).
- `/Z` (`0x80030474`): set flag `0x08000000` (narrow full-width Shift-JIS to half-width via `0x80093A68`).
- `/z` (`0x80030488`): clear flag `0x08000000`.
- `/Pxy` (`0x800304A0`): 2 hex digits setting CLUT/color (`0x36($ctx) = x`, `0x34($ctx) = y`).

## Text Source 1: `EVENT/MESS01.BDP` – `MESS04.BDP` (verified)

Each file is a 1-entry `.BDP` archive whose payload begins with `@MES951201\r\n<count>\r\n`, followed by `<count>` CRLF-terminated Shift-JIS message strings (no binary pointer table on disc; pointers are built at load time by `0x8001CD08`, max 2,048 bytes per line).

| File | Route (guess/verify in P2) | Payload Size | Declared Lines | Notes |
|---|---|---:|---:|---|
| `EVENT/MESS01.BDP` | Route 1 | 160,341 B | 1,387 | Lines `0..229` identical across all 4 files |
| `EVENT/MESS02.BDP` | Route 2 | 154,937 B | 1,339 | Lines `0..229` identical across all 4 files |
| `EVENT/MESS03.BDP` | Route 3 | 153,065 B | 1,357 | Lines `0..229` identical across all 4 files |
| `EVENT/MESS04.BDP` | Route 4 | 138,143 B | 1,335 | Lines `0..229` identical across all 4 files |
| **Total** | | **606,486 B** | **5,418 slots** | **4,325 unique strings** (1,093 duplicate slots across the 4 banks) |

- Referenced by `EVENT/EVENT1.BDP`..`EVENT4.BDP` (event offset table of 484 `u32` entries, `0x000..0x78F`, followed by event blocks with 16-bit message IDs loaded into `expand_mess` at `0x8001EF84`, `0x8001F108`, `0x8001FF94`, `0x8001FFD0`).
- **Branches** (`tools/branches.py` -> `branches.tsv`, checked by `tests/test_story.py`): `0x8001EAB0` runs event N from table entry N to its last record, `0x8001ECEC` shows one record. Type 0 (176 bytes) is a line, type 1 (48 bytes) a choice; both hold the next record's file offset as a `u32` at +0x0C, 0 at the end, and records are stored last to first. Type 2 (16 bytes) shows a last picture and ends the event. A line has 20 `(portrait, message, sound, -)` slots of `s16` at +0x10. The engine shows slot `5 * option + level`: option is the index picked in the event's last choice (`gp+0x8C0`, 0 before any), level comes from the measure at +0x08 through `0x8001E2A0` (jump table `0x80012020`). Message 0 shows nothing.
- **Measures** (`MEASURES` in `tools/branches.py`): 0 and 2 affection 40/75, 3 the same reversed (diary, warmest first), 1 affection 50, 210 affection 60, 10 progress by 34, 50/60/70 academics/athletics/stamina by 34, 212/217/216 academics 40/70/80, 218 academics by 20, 219 academics 40/70, 214 a throw of three (each record throws again), 211 always level 1, all others level 0. No measure in use reaches level 4, most stop at 1 or 2, so about 80 lines sit in slots the game never picks.
- **Diary:** from entry 174 on, three entries make a day: the diary entry, the replies, the responses (`0x8001FFFC`; `0x80020308` reads the response at the entry's number + 2). The quiz's choices (slots 42-62) end their events; code runs the next one (`0x800279FC`).
- Quirk of the original: in route 2 one of the five slots of option `m2_0834` (records 0x114E0 and 0x11670) points at message 835, the text of the other option. It is slot 4, which their measure (1) never picks, so it is never seen.

## Text Source 2: `SLPS_003.93` (EXE Menus, Lists, Credits, Name Entry, Save/Load)

Strings live in three regions of `SLPS_003.93`: `.rodata` (`0x8001002C..0x80012DDC`), `.data` (`0x8006CF74`), and `$gp`-relative `.sdata` (`0x800AD8A8..0x800AE064`). Pointer tables live in `.data` (`0x800684CC..0x8006D574`) plus inline `lui`/`addiu` refs in `.text`.

### Complete EXE String Tables (verified: `map_exe_ptrs.py` + full string dump)

| Category | Pointer Table RAM | Count | String Storage RAM | Examples / Notes |
|---|---|---:|---|---|
| Daily schedule actions | `0x800684CC`..`0x800684E4` | 7 | `.rodata` (`0x8001002C..44`) + `.sdata` (`0x800AD8A8..C0`) | `情報収集`, `勉強`, `運動`, `アルバイト`, `買物`, `睡眠`, `システム` |
| Days of week | `0x80068520`..`0x80068538` | 7 | `.sdata` (`0x800AD8C8..E0`) | `日`, `月`, `火`, `水`, `木`, `金`, `土` (second copy at `0x800ADBB0..C8` via `0x8006CFF0` table) |
| Basic stats | `0x80068564`..`0x80068570` | 4 | `.sdata` (`0x800AD8E4..F4`, `0x800AD8B8`) | `体力`, `学力`, `運動`, `容姿` |
| Personality stats | `0x80068594`..`0x800685B0` | 8 | `.sdata` (`0x800AD8FC..934`) | `優しさ`, `厳しさ`, `情熱`, `冷静`, `献身`, `自尊`, `現実`, `理想` |
| Part-time jobs | `0x80068694`..`0x800686A4` | 5 | `.rodata` (`0x80010124..48`) + `.sdata` (`0x800AD95C..64`) | `道路工事`, `警備員`, `ファーストフード`, `喫茶店`, `レンタルビデオ` |
| Job labels | `0x800AD96C`..`0x800AD970` | 2 | `.sdata` (`0x800AD974`) + `.rodata` (`0x80010154`) | `時給 :`, `土日のみ可` |
| Shop / Gift items | `0x80068788`..`0x800687D4` | 20 | `.rodata` (`0x80010178..9C`) + `.sdata` (`0x800AD97C..EC`) | `ＣＤ`, `花束`, `指輪`, `時計`, `人形`, `詩集`, `靴`, `ゲーム`, `洋服`, `小説`, `帽子`, `マンガ`, `ハーブ`, `まりも`, `鏡`, `参考書`, `鉄アレイ`, `ドリンク剤`, `イヤリング`, `オルゴール` |
| Price label | `0x800ADA04` | 1 | `.sdata` (`0x800AD9FC`) | `値段 :` |
| School locations | `0x80068848`..`0x80068854` | 4 | `.rodata` (`0x800101D8`) + `.sdata` (`0x800ADA10..20`) | `実習棟`, `管理棟`, `グラウンド`, `体育館` |
| Ending credits | `0x8006887C`..`0x800691DC`, stride 8 | 301 pointers, 100 targets | `.rodata` (`0x800102BC..0x80010D57`) + `.sdata` (`0x800ADA48..73`) | 99 nonempty strings plus the shared spacer. Translate per D3. |
| Memory card messages | `0x8006CF14`..`0x8006CF70` + `0x800ADB14..18` | 26 | `.rodata` (`0x800126A8..0x800128A3`) | Save/load/format/corrupt/full prompts (incl. half-width katakana `ﾌｫ-ﾏｯﾄ...`) |
| Memory card save title | `lui/addiu` at `0x80021EE4` | 1 | `.data` (`0x8006CF74`, 64-byte slot) | `　ｍ　～　君を伝えて　～　` (PS1 BIOS Memory Card Shift-JIS header) |
| Date & debug formats | `lui/addiu` in `.text` | 6 | `.rodata` (`0x80012CB8..0x80012D07`) | `%2d月%2d日(%s)`, `[%4d:%4d]`, `[優しさ:%4d]`..`[現実:%4d]` |
| Name / birthday entry | `0x8006D4E8..F8` + inline defaults | 5 prompts, 5 defaults | `0x80012D08..0x80012DDF`, `0x800AE050..67` | Default name `うえの` `こうすけ`, month/day `１０` `０１`, blood type `Ａ  ` |
| Name-entry & date grids | `0x8006CFF0..0x8006D088`, `0x8006D128..0x8006D4E4`, `0x8006D4FC..0x8006D574` | 310 pointers | `.sdata` (`0x800ADB30..0x800AE03F` with a gap at `0x800ADBCC..D7`) | 32 ASCII dates, 7 weekdays, two 120-key pages and 31 full-width dates. The `AB` key also has a code reference at `0x80029534`. |
| Runtime error strings | `lui/addiu` in `.text` | 2 | `.rodata` (`0x80011E9C..0x80011EDD`) | `エラー：改行がありません`, `番号[%d]が未定義です、最大は[%d]番です` |

### Non-Text / Untouchable EXE String Tables (DO NOT TRANSLATE)

- `0x8006846C..0x8006848C`: unused `.STR` paths (`\PTOPA.STR;1`, etc.)
- `0x800691E0..0x8006A228`: `GIRL` and `BG` relative filenames (`00\A01_0101`, `00\BG00`, etc.)
- `0x8006CE34..0x8006CE68`: `\EVENT\EVENT1-4.BDP;1`, `\EVENT\MESS01-04.BDP;1`
- `0x8006D628..0x8006D66C`: `AD01_00.STR;1`..`AD06_00.STR;1`
- `0x800943E8..0x800943F8`, `0x800AE0E4`: `\SND\*.BDP;1`
- `0x80011E90`: `@MES951201` (validated by `strcmp` in `0x8001CD54`!)
- `0x800ADAE8..0x800ADB04`: `/x`, `/n`, `bu00:`, `bu10:`, `*`
- `0x80013680..0x80014D2C`: Sony PsyQ SDK strings

## Phase 4 extraction (verified by `tests/test_extract.py`)

Run `python -X utf8 tools/extract.py` to unpack the verified disc and generate missing JSON banks. Existing files are preserved. Use `--out work/fresh` for a clean comparison and `--lang en` to select the target field. The codec in `tools/tbl.py` uses a CP932 table generated in memory. The original script needs no hex escapes.

- `MESS01..04.json` keep one row per physical slot. The ID matches the viewer, e.g. `m1_0230`. The offset starts at the first byte of the BDP payload. Keep the order, including the 194 data rows (177 event labels, 4 diary headers, 4 name templates and 9 empty slots). `dup` links matching slots in the shared 0–229 prefix by index. Similar lines elsewhere remain independent. Each diary block has a label, three diary variants, four reply choices and four responses. Confirm box assignments in the marker build. Message `max` stays null until measured.
- Tokens preserve the slash codes verbatim after encoding. Preserve `{tab}`, spaces, `{x00}` and `{x01}`. The 3,719 lowercase page waits include 3,718 `{k}{n}` pairs and a final lone `{k}` at `m3_0234`. Also check the uppercase `{K}` in `m1_0627`. Keep both originals for the Japanese roundtrip.
- `exe.json` keys each string by RAM address prefixed with `e`. `ptr` gives every pointer word and `lui` every adjacent LUI/ADDIU pair by the first instruction's address. The references are uppercase hex RAM addresses. `also` lists additional uses of the same string. The 497 rows include five engine format strings and the blank credits spacer marked as data. `max` gives the in-place byte budget excluding the NUL. Preserve these physical limits separately from later pixel measurements. The CD item ends at `0x800AD9F0` inclusive, so its next three bytes must stay untouched.
- The gate reconstructs the four complete BDPs, accounts for 5,525 bytes in 21 EXE extents including terminators and fill, and checks 700 pointer words and 22 instruction pairs. A separate kana/name scan includes all 660 BDP entries after decompression. Incidental matches outside the script were TIM pixels and two sequential kana conversion tables. Short fragments, dynamically built text and lettering drawn as graphics still need in-game checks.
