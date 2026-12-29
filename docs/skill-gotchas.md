# Skill Gotchas

- `references/emulator-qa.md`: In PCSX-Redux `L.on_exec(addr, fn)`, setting `PCSX.getRegisters().pc` does not skip the hooked instruction (the hooked `jal` still executes after the callback returns); to skip a call cleanly, patch the instruction in RAM (`nop`/`ori`/`j`) and call `PCSX.invalidateCache()` before it executes.
