# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1 passed 2026-12-29). No build yet.
- **Done:**
  - Phase 0 (2026-12-29): repo wired, tools fetched, emulator selfcheck ok, disc unpacked to `work/disc/tree`.
  - Phase 1 (2026-12-29): complete recon recorded in `docs/re/` (`disc-and-formats.md`, `exe-and-code.md`, `text.md`, `graphics.md`, indexed in `docs/re/README.md`).
    - Verified no prior translation patches or official English release, and **zero FMVs** on disc (all 18 `XA/*.STR` are pure XA audio, 0 video sectors; Tracks 2–5 are CD-DA).
    - Verified `.BDP` container format & 16-bit checksum across all 393/393 files, and `0xF1` LZSS compression across all 313/313 blocks (0 errors, 0 trailing bytes; no compressed text).
    - Mapped `SLPS_003.93` (load `0x80010000`, end `0x800AE800`, entry `0x8003A8E0`, `$gp = 0x800AD898`, BSS `0x800AE124..0x800D057C`, heap `0x800D0580`), embedded 11×11 & 6×11 half-width ASCII font (`0x8006DE24`), text renderer (`0x8002FFE4`, `0x80030518`), slash codes (`0x80030414`), `/xNN` macros (`0x8001D28C`), and dialogue 2-byte step quirk (`0x8001C8C0`, must hook in Phase 5 for 1-byte ASCII).
    - Mapped all text ranges: `EVENT/MESS01-04.BDP` (5,418 CRLF-delimited Shift-JIS slots, 4,325 unique, dynamic `malloc` load, `/n`, `/k`, `/x00`, 1 `/K` typo) and all EXE pointer tables (`0x800684CC..0x8006D574` + `.sdata`/`.rodata`).
    - Completed full graphics-text survey of all 420 TIMs + `SIG.BDP` (17 UI TIM assets with Japanese text across 14 BDPs, incl. 3× status-bar copies and 2× system-menu copies; 0 Japanese UI text in `BG*` or `GIRL*`).
- **Next:** phase 2 (Debug tool). Key RAM leads already verified in `docs/re/exe-and-code.md`:
  - Player struct `0x800C2FD0` (name, month `+0x14`, day `+0x15`); NPC array `0x800C35F0..0x800C3708`; active heroine route `0x800AE32C` (`0..3`); loaded `EVENT`/`MESS` handles `0x800AE154`/`0x800AE158`/`0x800AE15C`.
  - Four callers of `expand_mess(bank, id)` (`0x8001D28C`): `0x8001EF84`, `0x8001F108`, `0x8001FF94`, `0x8001FFD0` (ideal for string viewer & `drawlog`).
  - Leftover debug stat overlay at `0x800284C0` / `0x8002854C` (`[優しさ:%4d]`, `[%4d:%4d]`).
  - Build `tools/debug/scenes.tsv` and Lua warp/string-viewer script so `scene_states.py regen` reaches every scene, menu, profile card, minigame, and ending from cold boot.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the emulator's own window was not tried: it needs a person at
  the machine. Scripted input works. To try it, run `tools/pcsx/pcsx-redux.exe` and open the disc's `.cue`.
