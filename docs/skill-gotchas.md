# Skill Gotchas

- `scripts/qa_gate.py` / `docs/polish.md`: a Minor finding can name several ids (`m1_0992, m1_0993 - ..` or with `/`). A script that reads one id per line never sees those; count the open `- [ ]` lines after any per-id pass.
- `references/platform-ps1.md`: a name entry that appends the key's string takes one-byte letters with no insert change, but its validity test may read two bytes at a time (here a one-letter name counted as empty), and its backspace and cursor assume two bytes per cell.

- `references/pipeline.md` — A PS1 word-aligned string can be followed by unrelated bytes inside its final word. Here the CD label at `0x800AD9EC` has one NUL then `CD 78 00`. Check the padding before assigning a writable size.

- `references/platform-ps1.md` — mkpsxiso 2.30 combines a five-BIN dump into one BIN. Compare consecutive slices including the audio pregaps against each source track and check the new CUE indexes in absolute sectors.
- `references/platform-ps1.md` — Half-width glyphs here still use a full 16×12 texture slot on a cache miss. Increasing the descriptor count alone left earlier glyphs overwritten on the ASCII stress page.
- `references/emulator-qa.md` — A shot three frames after the first page wait sometimes shows the background alone. Let ten frames pass before capturing the page and twelve before confirming.
- `references/pipeline.md` — Measure around moving sprites too. The diary avatar covered part of the eighteenth W on line seven even though the paper extended beyond that cell.

- `references/emulator-qa.md`: In PCSX-Redux `L.on_exec(addr, fn)`, setting `PCSX.getRegisters().pc` does not skip the hooked instruction (the hooked `jal` still executes after the callback returns); to skip a call cleanly, patch the instruction in RAM (`nop`/`ori`/`j`) and call `PCSX.invalidateCache()` before it executes.
- `references/pipeline.md`: a proportional font also narrows the spaces that printf formats pad with (`%6d`), so numbers slide left. Grep the formats for a padded width and give their padding the old cell width.
- `references/pipeline.md`: when the engine has an escape character, encode it in the program's strings too, not only in the message banks: `%2d/%2d` lost its slash and the space after it.
- `references/platform-ps1.md`: sprite lists can mix record sizes. Here fixed-size 8x8 and 16x16 sprites have no w and h fields (16 bytes, not 20), so a fixed stride misreads everything after the first one.
- `references/graphics.md`: rebuilding a background from sibling pictures by majority fails where the same kana sits at the same place on most of them. Detect the ink by colour and take only pixels from pictures without ink nearby.
- `scripts/review_agent.py`: `codex exec` can hang after it has written its report (3 of 57 runs), so a pool waiting for the exit never ends. `tools/review.py` waits for the finished report, then stops that run by its PID.
- `assets/batches.py`: `pairs()` used one name for a function and a local variable (`shown`), which raises UnboundLocalError; renamed in this repo's copy.
- `assets/batches.py`: `chapters()` that skips deduplicated copies hides them from the story pass and still counts them as placed: a changed reply leaves its chapter, and the old verdict, untouched. Dedupe for translation only, write every occurrence for review, and count coverage from the ids written.
- `references/translation.md` §Review: key a chapter's branches by event record, never by message id: two menus can share an option, and one line can be a reply here and a sequel there. Trace how the engine picks a slot (here option x 5 + a level from a stat) and label the alternatives with it; "versions" in list order read as a sequence. Test with paths read by hand from the records: comparing the table with its own generator passed while both were wrong.
- `references/translation.md` §Review: choice branches can be read from the event script (next-record pointers and message ids) instead of guessed from id order; putting each reply beside its response found 14 Important issues that three earlier story rounds had missed or filed as Minor.
- `references/emulator-qa.md` §emu.py: `--route-str` silences a Lua script's own button presses, so a warp that presses its way to a scene stops working. Drive the buttons from Lua, or from the route, never both.
- `references/emulator-qa.md` §Screen tour: when several event numbers share one data record, tour them by the number the game uses (here the diary's): the first number found picked another screen, and 20 replies per route were never shown.
- `references/emulator-qa.md` §Visual QA: a reviewer brief must not call an agent's default "the owner's decision". Name the ruling and who made it.
- `references/pipeline.md` §Marker: give the marker build its own output file. Here it replaced the English disc in `build/`, so running the phase 5 check made the phase 8 evidence look stale, and every English build threw away the marker's cached evidence.
- `references/emulator-qa.md` §Visual QA: when several reviewers independently call a faithful detail "empty" or "missing", measure it against the original before writing a waiver: our stacked dots were half the size of the Japanese ones.
- `references/translation.md` §Layout: a wrapper that only moves one word down leaves orphans. Searching all breaks of the last four lines (same line count) removed every one that isn't a name.
