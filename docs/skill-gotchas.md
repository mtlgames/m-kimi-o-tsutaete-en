# Skill Gotchas

- `references/pipeline.md` — A PS1 word-aligned string can be followed by unrelated bytes inside its final word. Here the CD label at `0x800AD9EC` has one NUL then `CD 78 00`. Check the padding before assigning a writable size.

- `references/platform-ps1.md` — mkpsxiso 2.30 combines a five-BIN dump into one BIN. Compare consecutive slices including the audio pregaps against each source track and check the new CUE indexes in absolute sectors.
- `references/platform-ps1.md` — Half-width glyphs here still use a full 16×12 texture slot on a cache miss. Increasing the descriptor count alone left earlier glyphs overwritten on the ASCII stress page.
- `references/emulator-qa.md` — A shot three frames after the first page wait sometimes shows the background alone. Let ten frames pass before capturing the page and twelve before confirming.
- `references/pipeline.md` — Measure around moving sprites too. The diary avatar covered part of the eighteenth W on line seven even though the paper extended beyond that cell.

- `references/emulator-qa.md`: In PCSX-Redux `L.on_exec(addr, fn)`, setting `PCSX.getRegisters().pc` does not skip the hooked instruction (the hooked `jal` still executes after the callback returns); to skip a call cleanly, patch the instruction in RAM (`nop`/`ori`/`j`) and call `PCSX.invalidateCache()` before it executes.
