# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build, not started (phase 2 passed 2026-12-29). No build yet.
- **Done:**
  - Phase 0 (2026-12-29): repo wired, tools fetched, emulator selfcheck ok, disc unpacked to `work/disc/tree`.
  - Phase 1 (2026-12-29): complete recon recorded in `docs/re/` (`disc-and-formats.md`, `exe-and-code.md`, `text.md`, `graphics.md`, indexed in `docs/re/README.md`). Zero FMVs on disc; `.BDP` container & `0xF1` LZSS verified 100%; `SLPS_003.93` font/renderer/dialogue loop & all text ranges mapped; full 420-TIM graphics-text survey complete (17 UI TIM assets across 14 BDPs).
  - Phase 2 (2026-12-29): complete debug tool, save editor, and string viewer verified (`37/37 ok`: 35 scenes + 2 edited saves, 0 `SAME PICTURE` warnings, `tools/check.py` green).
    - `tools/debug/warp.lua` + `tools/debug/scenes.tsv`: 35 cold-boot warps covering boot logo, opening school crest (`翔`), title start/menu, name entry (hiragana + katakana/alpha/digits), birthday & blood-type entry, prologue quiz choice box, daily schedule (ability & personality tabs), school map, part-time jobs, gift shop, system submenu, save & load screens, all 4 heroine profile cards (`POLPOL1..4`), exchange diary (read, reply, present, 10 date spots), all 4 heroine route intros, date & sickbed events, good/bad endings (incl. secret Mayumi route), and scrolling credits; opt-in `GOD` and `FAST` cheats.
    - `tools/debug/save.py` + `tools/debug/save_layout.md` + `tests/test_save.py`: PS1 memory card (`BISLPS-00393`) save editor verified bit-for-bit against a genuine game-written base save (`work/saves/base.mcd`) and `SLPS_003.93`'s 12-word `(hash9, hash21)` chunk checksum (`0x80020FD0`). Two edited saves (`work/saves/test_kaoru_mid.mcd`, `work/saves/test_mayumi_late.mcd`) verified cold-boot loading via Title -> Continue -> Slot 1 straight into the Daily Schedule (`--sav-cases`).
    - `tools/debug/string_viewer.py` (driving `warp.lua` viewer mode): hooks `expand_mess` (`0x8001D28C`), forces instant-print (`0x8001C918`), logs `TEXT m<route>_<id>` for `textcover.py`, captures every dialogue page at `wait_confirm` (`0x8001CBAC`), and builds 2x-zoomed dialogue contact sheets (`work/qa/viewer_test/sheet.png` verified on `MESS01` 230–234).
- **Next:** phase 3 (Identity build).
  - Write `tools/build.py` (or repack test) using `mkpsxiso` v2.30 (`tools/mkpsxiso/mkpsxiso-2.30-win64/mkpsxiso.exe`) over `work/disc/layout.xml` (relative paths) and prove the rebuilt Track 1 `.bin` is byte-identical to `rom/m [emu] - Kimi o Tsutaete (Japan) (Track 1).bin` (SHA-1 in `rom.sha1`) as an automated test in `tests/`.
  - Also roundtrip-test our `.BDP` packer/checksum and `0xF1` LZSS compressor/decompressor against the disc archives so Phases 4–7 can rebuild assets cleanly.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the emulator's own window was not tried: it needs a person at
  the machine. Scripted input works. To try it, run `tools/pcsx/pcsx-redux.exe` and open the disc's `.cue`.
