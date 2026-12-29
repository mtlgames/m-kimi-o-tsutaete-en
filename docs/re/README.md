# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc-and-formats.md](disc-and-formats.md) | Prior work, disc layout, `.BDP` container & checksum (393/393), `0xF1` LZ compression (313/313), `0x0321` sprite layouts, FMV check | verified |
| [exe-and-code.md](exe-and-code.md) | `SLPS_003.93` header & memory map, free space candidates, embedded 11×11 / 6×11 font & renderer, `0x8001C8C0` 2-byte step quirk, Phase 2 debug leads | verified (free space candidates marked guess) |
| [text.md](text.md) | Shift-JIS encoding, high/low-level slash & `/xNN` control codes, `EVENT/MESS01-04.BDP` (5,418 slots / 4,325 unique), EXE pointer tables & ranges | verified |
| [engine.md](engine.md) | Proportional font and date positions of the English build, renderer changes, EXE relocation, event choices, measured limits, marker evidence and remaining QA | verified on the marker build; the English build seen in 27 cold-boot scenes |
| [graphics.md](graphics.md) | Complete survey of all 420 TIMs + `SIG.BDP` (17 UI TIM assets with Japanese text across 14 BDPs, incl. 3× status-bar copies & 2× system-menu copies), the English redraw of each row, sprite record format | verified |
