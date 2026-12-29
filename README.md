# m [emu]: Kimi o Tsutaete English translation

Unofficial English fan translation of **m [emu]: Kimi o Tsutaete** (ｍ～君を伝えて～, PlayStation, Nexus Interact / DaZZ,
1996, SLPS-00393): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

In progress; nothing is playable in English yet. `docs/status.md` has the current phase.

| Part | Status |
|---|---|
| Dialogue / story | Not started |
| Menus, items, system messages | Not started |
| Title screen, graphics with text | Not started |
| Credits | Not started |

Known issues: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build the disc

The build makes the English disc from your dump: all five tracks in one BIN with a CUE sheet.
Use Windows x64, Python 3.12+ and your own five-track dump. Install Pillow, and pytest to run the checks.

```sh
git clone https://github.com/mtlgames/m-kimi-o-tsutaete-en
cd m-kimi-o-tsutaete-en
# copy your dump (.cue and all five .bin files) to rom/
#   Track 1: 189768768 bytes, SHA-1 4fed0821240bc656ecce6977da5135cf21098ee2 (the build refuses any other dump, see rom.sha1)
# Unzip mkpsxiso v2.30 win64 into tools/mkpsxiso/mkpsxiso-2.30-win64/ (both EXEs) and armips v0.11.0 into tools/armips/.
python -X utf8 tools/build.py                          # -> build/m_kimi_o_tsutaete_en.cue + .bin
python -X utf8 tools/check.py                          # dump hash, rebuild and archive tests
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Nexus Interact's and is included only so
the translation can be checked against it. m [emu]: Kimi o Tsutaete is (c) 1996 Nexus Interact / DaZZ; this project is
not affiliated with them. Do not share patched discs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
