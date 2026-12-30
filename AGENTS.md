# m [emu]: Kimi o Tsutaete (PS1, SLPS-00393) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<SKILL_DIR>/SKILL.md`; `python tools/skill.py` prints the directory holding its SKILL.md). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Once per clone: `git config core.hooksPath tools/hooks`
- Setup:    `python -X utf8 tools/doctor_check.py`  (phase 0 check, boots the original disc)
- Check:    `python -X utf8 tools/check.py`  (dump hash, tests, translation gate, disc write check; the pre-commit hook runs this)
- Text:     `python -X utf8 tools/check_translation.py`  (lint, story gate, graphics; `tools/batches.py`, `tools/review.py` and `tools/gfx.py` do the parts)
- Build:    `python -X utf8 tools/build.py`  -> build/m_kimi_o_tsutaete_en.cue + .bin  (`--identity`: the unchanged disc)
- Markers:  `python -X utf8 tools/check_marker.py` builds `build/marker.cue` with `--marker` and verifies the width tour. See `docs/re/engine.md`.
- Smoke:    `python -X utf8 tools/skill.py emu.py build/m_kimi_o_tsutaete_en.cue --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- Regen:    `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom "rom/m [emu] - Kimi o Tsutaete (Japan).cue" --warp tools/debug/warp.lua --out work/states --debugger --jobs 4 --resume --sav-cases "work/saves/test_*.mcd" --sav-route "2000 -;6 start;300 -;6 start;300 -;6 start;120 -;6 right;60 -;6 circle;750 -;6 circle;90 -;6 circle;1400 -" --sav-flag 800AE330=02`
- QA tour: `python -X utf8 tools/tour.py run` and `tools/screens.py run` (unchanged blocks are skipped), then both with `sheets`, `python -X utf8 tools/check_qa.py init`, new verdicts (`docs/visual-qa-brief.md`), `python -X utf8 tools/check_qa.py`. Don't build while a tour runs.
- Viewer:   `python -X utf8 tools/debug/string_viewer.py --route 1 --start 230 --end 234 --out work/qa/viewer_test`
- Release:  `python -X utf8 tools/release.py --version 1.0 --force`  (full release gate + Track 1 xdelta3 zip; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py`  (lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original disc: `rom/m [emu] - Kimi o Tsutaete (Japan).cue` + 5 `.bin` tracks (gitignored). Track 1 is the data track, the only one patched (SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`); tracks 2-5 are CD audio. The square brackets in the name are wildcards in globs: quote or escape them.
- Unpacked disc: `work/disc/tree`, layout `work/disc/layout.xml`; from `work/disc`: `../../tools/mkpsxiso/mkpsxiso-2.30-win64/dumpsxiso.exe -x tree -s layout.xml "../../rom/m [emu] - Kimi o Tsutaete (Japan).cue"`.
- Emulator: this repo's own copy in `tools/pcsx/` (PCSX-Redux QA fork qa-3, https://github.com/mtlgames/pcsx-redux/releases/tag/qa-3), BIOS `tools/bios/scph5500.bin`. Other tools: mkpsxiso v2.30, armips v0.11.0, xdelta3 v3.1.0. All gitignored; restore with `python -X utf8 tools/skill.py fetch_emu.py pcsx|psx-bios|mkpsxiso|armips|xdelta3 [--version V]`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose. Independent reviews: codex, through the skill's `review_agent.py`.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Emulator runs queue for machine-wide slots shared with other projects: start them in the background, get many shots from one run, never raise `EMU_SLOTS`.
- Keep commands short: split slow independent work into parts that run at the same time, and aim for about a minute per check script.
- Claude Code here trims long command output and whole-file reads: print only what you need, read files in parts, and say so in every dispatch.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
