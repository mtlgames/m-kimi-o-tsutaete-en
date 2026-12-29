# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon, not started (phase 0 passed 2026-12-29). No build yet.
- **Done:** repo wired (hooks, `tools/skill.py`, `rom.sha1`), tools fetched, emulator selfcheck ok on the original disc
  (boot, input, Lua), boot route reaches the title menu (はじめから / つづきから), disc unpacked to `work/disc/tree`.
- **Next:** phase 1. Leads from a first scan, all still guesses until recorded in `docs/re/`:
  - EXE `SLPS_003.93` loads at 0x80010000, entry 0x8003A8E0. It has about 77 Shift-JIS runs with kana (menus, jobs, places).
  - Script text looks like plain, uncompressed Shift-JIS in `EVENT/MESS01-04.BDP` (about 59-70k characters each, 261k in
    all; the four files open with the same lines, so expect a lot of shared text). `EVENT/EVENT1-4.BDP` are probably the matching scripts.
  - Every `.BDP` seen starts with the word 0x10F0, then a changing word (checksum?), a header size and an entry count.
  - The EXE has debug strings (`Npc.feeling0 pointer error (%d)`, `[%4d:%4d]`): look for a leftover debug display.
  - Graphics text seen so far: the title menu buttons and the title logo. `DIARY00/` holds the schedule, item and part-time job screens.
  - Voices are in `XA/` (18 files); `OPENING.WAV`, `ENDING.WAV`, `SYNC.WAV` and `CD_CHEPS.WAV` sit in the disc root and may be movies or XA, not checked.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) keyboard input in the emulator's own window was not tried: it needs a person at
  the machine. Scripted input works. To try it, run `tools/pcsx/pcsx-redux.exe` and open the disc's `.cue`.
