# Graphics-Text Survey

Complete survey of all image assets on the disc (**420 TIMs** across all 393 `.BDP` archives + standalone `DIARY00/M_ICON.TIM` + `SIG.BDP[1..2]` CLT/PXL).

- **Survey method (verified):**
  1. Decompressed all 313 `0xF1` blocks and decoded all 420 TIMs + `SIG.BDP` CLT/PXL (`work/qa/tim_survey/`).
  2. Rendered 1:1 visual inspection sheets of all 65 UI TIMs (plus high-contrast indexed renders for all 18 4bpp multi-CLUT atlases so no Japanese text could hide in a dark/unused CLUT 0 slot), all 104 `BG00..04` TIMs, and all 24 special `GIRL` / event CG TIMs.
  3. Ran `$SKILL/scripts/ocr_jp.py` across all 420 decoded TIMs as an OCR backstop: **0 hits in `BG00..04` (104 TIMs), 0 hits in `GIRL00..09` (251 TIMs), 12 hits in `UI`** (all confirmed in the table below, plus 5 short-kana / split-image UI TIMs caught by visual inspection).
  4. Verified title screen (`OPENING.BDP[33..35]`) and name/birthday/blood-type entry screen (`ENTRY.BDP[6..7]`) live in PCSX-Redux (`work/qa/smoke_jp/final.png`, `work/qa/recon_tour/final.png`).
- **Policy (`docs/decisions.md` D5):** Translate all graphics text (menus, buttons, tabs, profile cards, help bars, date/unit labels). The title logo subtitle `……君を伝えて……` is listed below; per D5 the Japanese logo stays only if it has no official English version (no official English logo exists, so the `m` + `[emu]` logo mark stays and `……君を伝えて……` / `はじめから` / `つづきから` are in scope to review/translate).

## English redraws (phase 6)

`tools/gfx.py` redraws the textures in the unpacked tree during `build.py --english`; no original art is committed.
`gfx_rows.py` holds one function per group. `gfx.py check` and `tests/test_graphics.py` fail when a pixel changes outside
the listed rectangles; `gfx.py preview NAME` writes before and after pictures to `work/gfx/`.

| Survey rows | Group in `gfx_rows.py` | English |
|---|---|---|
| 1 | - | Kept Japanese: `……君を伝えて……` is part of the logo, which has no official English version (D5). |
| 2 | `title_buttons` | New Game, Continue |
| 3, 4 | `entry_help`, `entry_tabs` | Select, Back, Finish; ABC, 123 (the key tables behind the tabs follow in phase 7) |
| 5, 6, 7 | `status_panel`, `stat_labels` | Stats, Traits; the 12 stat words; `/ ( )` in the date bar |
| 8, 9 | `jobs`, `jobs_copy` | The five jobs; Save, Diary, Profile, Give a Gift, Ask for a Date, Return As Is |
| 10 | `date_menu` | The same three buttons, ten date spots, the date bar |
| 11, 12 | `save_slots` | `/` in the date line; 円 removed, the coin icon already shows the yen sign |
| 13-16 | `profile_cards` | All seven lines, parchment and English watermarks rebuilt from the other cards |
| - (`BG02/EV_00_04`) | `scoreboard` | Backdrop of the baseball match: TEAM, 1 to 9 (added in phase 8: the survey had filed it as scenery, but it fills the screen) |
| - (`BG03/EV_09_02`) | `contest_sign` | Sign over the stage of the drama contest: Drama Contest (missed by the survey, added in phase 8) |
| 17 | - | Kept Japanese: `翔` is the school's crest, an emblem and not a message. |

- Sprite records of the `0x0321` entries: 20 bytes `u v x y clut tp w h a b 1000 1000`. With `tp` flag `0x1000` (8x8) or
  `0x2000` (16x16) the record is 16 bytes, without w and h. `RECORDS` widens Stamina and Studies to 40 px and moves four
  stat labels and two split tiles of `ICON01.BDP[22]` and `[25]` (verified in game, `daily_ability`, `daily_personality`).
- The game draws the numbers and weekday over the date bars; `tools/vwf.asm` moves them (see [engine.md](engine.md)).

## Tile/Texture-Drawn Japanese Elements (17 TIM assets across 14 BDP files)

| # | Archive & Entry | Comp | Format & Size | VRAM `(x,y,w,h)` | CLUTs | Screen / Context | Japanese Text Found | Scope / Notes |
|---|---|---|---|---|---:|---|---|---|
| 1 | `DIARY00/OPENING.BDP[33]` & `[34]` | `0xF1` | 16bpp, 160×240 ×2 (320×240 split) | `(512,0)` & `(768,0)` | 0 | Title screen background | `……君を伝えて……` under pink `m` / `[emu]` logo (`(C) 1996 NEXUS INTERACT / (C) 1996 DaZZ` is already English) | Title subtitle (`……君を伝えて……`); split across right edge of `[33]` and left edge of `[34]`. Keep `m` logo mark per D5. |
| 2 | `DIARY00/OPENING.BDP[35]` | `0xF1` | 8bpp, 256×256 | `(320,256,128,256)` | 1 | Title screen menu buttons | `はじめから` (green selected & brown unselected), `つづきから` (green selected & brown unselected); `PUSH START` ×2 (already English) | Translate both states of both buttons (`New Game`, `Continue`). |
| 3 | `DIARY00/ENTRY.BDP[6]` | raw | 16bpp, 320×240 | `(320,0,320,240)` | 0 | Name / birthday / blood-type entry screen BG | Bottom help bar: `○：選択　×：戻る　ＳＴＡＲＴ：入力終了` | Translate help bar in-place over green box. |
| 4 | `DIARY00/ENTRY.BDP[7]` | `0xF1` | 4bpp, 256×256 | `(320,256,64,256)` | 16 | Name entry character-set tabs | `L1 かな`, `カナ R1` (active & inactive tab states) | Translate tab labels (check actual alphabet/kana tab switching in Phase 2/5). |
| 5 | `COMMON.BDP[4]` | raw | 4bpp, 256×256 | `(640,0,64,256)` | 16 | Main UI / status panel / date bar | Status tabs: `L1 能力` / `性格` and `能力` / `性格 R1`; date bar: `月`, `日（　）` | **3 copies exist:** identical UI layout also in `DIARY00/DATE00.BDP[2]` and `DIARY00/ICON01.BDP[30]` — redraw all 3 consistently! |
| 6 | `DIARY00/DATE00.BDP[2]` | raw | 4bpp, 256×256 | `(640,0,64,256)` | 16 | Date / schedule status panel & date bar | Duplicate of `COMMON.BDP[4]`: `L1 能力`, `性格`, `能力`, `性格 R1`, `月`, `日（　）` | Keep synchronized with `COMMON.BDP[4]` and `ICON01.BDP[30]`. |
| 7 | `DIARY00/ICON01.BDP[30]` | `0xF1` | 4bpp, 256×256 | `(640,0,64,256)` | 16 | Main diary/status UI & stat labels | Duplicate status tabs (`L1 能力`, `性格`, `能力`, `性格 R1`) & date bar (`月`, `日（　）`) **PLUS** large stat/personality labels: `体力`, `学力`, `運動`, `容姿`, `情熱`, `冷静`, `優しさ` (split tiles), `厳しさ`, `現実`, `理想`, `献身`, `自尊` | Check `ICON01.BDP[0..29]` (`0x0321` CEL records) for exact UV rects & CLUTs of every split label (`優しさ`, `現実`, `理想`, `献身`, `自尊`). |
| 8 | `DIARY00/BAIT00.BDP[16]` | `0xF1` | 4bpp, 256×256 | `(704,0,64,256)` | 16 | Part-time job list & diary menu buttons | Jobs (normal & highlighted): `道路工事`, `警備員`, `ファーストフード`, `喫茶店`, `レンタルビデオ`; Diary menu (normal & highlighted): `セーブ`, `日記`, `プロフィール`, `プレゼント`, `デートの約束`, `このまま返す` | Exact UV rects & CLUTs in `BAIT00.BDP[0..15]`. Job buttons are duplicated in `DATE00.BDP[3]`. |
| 9 | `DIARY00/DATE00.BDP[3]` | raw | 4bpp, 256×256 | `(704,0,64,256)` | 16 | Part-time job buttons (duplicate sheet) | Duplicate of the 5 job buttons (normal & highlighted) from `BAIT00.BDP[16]`: `道路工事`, `警備員`, `ファーストフード`, `喫茶店`, `レンタルビデオ` | Keep synchronized with `BAIT00.BDP[16]`. |
| 10 | `MTP13/MTP13.BDP[8]` | `0xF1` | 4bpp, 256×256 | `(832,0,64,256)` | 16 | Diary reply / date-invitation buttons & date spots | Buttons: `このまま返す`, `プレゼント`, `デートの約束`; Date spots (large & compact list): `ショッピング`, `遊園地`, `カラオケ`, `公園`, `美術館`, `映画`, `海岸`, `水族館`, `コンサート`, `食事`; Header/bar: `月　日（　）の約束`, `の約束` | Exact UV rects & CLUTs in `MTP13.BDP[0..7]`. |
| 11 | `DIARY00/SYSTEM.BDP[8]` | `0xF1` | 8bpp, 256×256 | `(320,0,128,256)` | 1 | Save / Load system menu | `LOAD`, `SAVE`, `YES`/`NO` (already English); right-side slot units: `月`, `日`, `円` | **Exact byte duplicate** of root `SYSTEM.BDP[8]` — must update BOTH! |
| 12 | `SYSTEM.BDP[8]` (root) | raw | 8bpp, 256×256 | `(320,0,128,256)` | 1 | Save / Load system menu (uncompressed copy) | Exact pixel/CLUT duplicate of `DIARY00/SYSTEM.BDP[8]`: `月`, `日`, `円` | Update identically to `DIARY00/SYSTEM.BDP[8]`. |
| 13 | `DIARY00/POLPOL1.BDP[1]` | `0xF1` | 16bpp, 320×240 | `(320,256,320,240)` | 0 | Profile card: Takami Kamiya | `神谷 高美`, `10月2日生まれ`, `おとめ座`, `Bがた`, `まりもがすき`, `古臭いものきらい`, `テニス部` (English watermarks `Name/Birth/Star/Blood/Favorite/Club` behind text) | Translate all 7 lines over clean inpainted parchment preserving watermarks. |
| 14 | `DIARY00/POLPOL2.BDP[1]` | `0xF1` | 16bpp, 320×240 | `(320,256,320,240)` | 0 | Profile card: Kaori Musashino | `武蔵野 香`, `12月10日生まれ`, `へびつかい座`, `Bがた`, `おしるこがすき`, `うみうしがきらい`, `陸上部` | Translate all 7 lines over clean inpainted parchment. |
| 15 | `DIARY00/POLPOL3.BDP[1]` | `0xF1` | 16bpp, 320×240 | `(320,256,320,240)` | 0 | Profile card: Miyuki Haneda | `羽田 みゆき`, `11月22日生まれ`, `てんびん座`, `ABがた`, `クラシックがすき`, `いぬがきらい`, `演劇部` | Translate all 7 lines over clean inpainted parchment. |
| 16 | `DIARY00/POLPOL4.BDP[1]` | `0xF1` | 16bpp, 320×240 | `(320,256,320,240)` | 0 | Profile card: Mayumi Akasaka | `赤坂 真弓`, `9月30日生まれ`, `おとめ座`, `Aがた`, `いちご大福[すき]`, `夜勤大きら[い]`, `天文部` (hair overlaps right edge of lines 5–6) | Translate all 7 lines; preserve hair overlap cleanly. |
| 17 | `DIARY00/OPENING.BDP[21]` & `[22]` | `0xF1` | 8bpp, 160×240 ×2 | `(768,0)` & `(896,0)` | 1 | Opening sequence school card | `SHOUKA IZUMI GAKUEN HIGH-SCHOOL` (already English) + large decorative embossed crest kanji `翔` on right half (`[22]`) | Decorative school crest emblem (likely keep Japanese as art; verify in opening sequence). |

## Verified No-Japanese-Text Graphics Assets

- **`SIG.BDP[1..2]`** (8bpp 256×256 CLT+PXL): `Nexus Interact` English logo only.
- **`DIARY00/M_ICON.TIM`** (4bpp 16×48): Memory card animated `m` icon only.
- **`DIARY00/DIARY00.BDP[2..3]`**, **`DIARY00/PAPER.BDP[0]`**: Blank diary cover & lined paper.
- **`DIARY00/ITEM00.BDP[40]`**: Gift/shop item icons (no readable Japanese text).
- **`DIARY00/SCH00.BDP[5]`**: Isometric school campus buildings (labels are font-drawn from EXE `0x80068848`).
- **`DIARY00/SL_MG.BDP[16..19]`**, **`MG00/MG00..04.BDP`**: Chibi character sprite sheets (no Japanese text).
- **`DIARY00/OPENING.BDP[0..20, 23..32]`**: Character portraits and sky/scene stills.
- **`BG00..BG04` (104 TIMs)**: Digitized real-world photographs only, no UI, chapter or ending cards. All were looked at again in phase 8: the scoreboard and the contest sign above are redrawn; the festival stalls of `EV_04_01`, the temple lantern of `EV_04_02` and the shop sign of `CO_03_05` stay, as signs in photographs of real places (D14).
- **`GIRL00..GIRL09` (251 TIMs)**: Character standing portraits, event CGs, and 10 ASCII placeholder cards (`17-01`..`17_10` in `GIRL09/A17_01..10.BDP`).
