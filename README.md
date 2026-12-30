# m [emu]: Kimi o Tsutaete English translation

Unofficial English fan translation of **m [emu]: Kimi o Tsutaete** (ｍ～君を伝えて～, PlayStation, Nexus Interact / DaZZ,
1996, SLPS-00393): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own Redump dump of the Japanese game. Do not share pre-patched discs.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory card
(`.mcd`) or screenshot helps most.

## Translation status

Complete and verified across all four heroine routes, menus, exchange diary, profile cards, endings, and credits. See
`docs/status.md` for the verification record.

| Part | Status |
|---|---|
| Dialogue / story (all 4 routes & endings) | Translated (proportional font, all 5,224 live lines) |
| Exchange diary (entries, replies, backlog) | Translated (proportional word-wrapped layout) |
| Menus, items, jobs, system & memory card | Translated (189 EXE display strings) |
| Name, birthday & blood type entry | Translated (8-letter English names, A/B/O/AB blood types) |
| Title screen, graphics with text | Translated (17 textures redrawn; logo subtitle 君を伝えて, school crest 翔, and small real-world photo signs kept Japanese) |
| Credits | Translated |

### Base disc (Redump)

Only Track 1 is patched; keep the original `.cue` and untouched CD-DA audio Tracks 2–5.

- **Redump:** `m [emu] - Kimi o Tsutaete (Japan)` (`SLPS-00393`)
- **Track 1:** `m [emu] - Kimi o Tsutaete (Japan) (Track 1).bin`
  - Size: `189,768,768` bytes
  - CRC32: `7202C09B`
  - MD5: `2098ef01b31afcf91bd483b111facb47`
  - SHA-1: `4fed0821240bc656ecce6977da5135cf21098ee2` (pinned in `rom.sha1`)
- **Tested in:** PCSX-Redux (qa-3) with `SCPH-5500` BIOS. Always **cold-boot** the patched disc (do not load Japanese
  savestates).

### Known issues & translation notes

- **Kaori Musashino (D9):** 武蔵野 香 has no reading in the game; rendered as Kaori.
- **Kept Japanese (D12, D14):** Title subtitle `君を伝えて`, opening school crest `翔`, small signs in real-world
  photographs (festival stalls, temple lantern, shop sign), and `神` on a festival coat.
- **Profile card zodiac signs:** Follow the 1996 13-constellation Ophiuchus zodiac used by the Japanese original.
- **Wording (D13):** One swimsuit joke by Kamiya (age 15) uses milder English phrasing than the literal Japanese.
- **Japanese saves:** Existing memory card saves written by the Japanese disc retain their stored Japanese player names and
  empty-slot labels when loaded.
- Additional bug reports: see [Issues](../../issues).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, visual QA, release. |
| `tests/` | pytest suite. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build the disc

The build makes the English disc from your dump: all five tracks in one BIN with a CUE sheet (and `tools/release.py` extracts
Track 1 to build the `.xdelta` patch). Use Windows x64, Python 3.12+ and your own five-track dump. Install Pillow, and pytest
to run the checks.

```sh
git clone https://github.com/mtlgames/m-kimi-o-tsutaete-en
cd m-kimi-o-tsutaete-en
# copy your dump (.cue and all five .bin files) to rom/
#   Track 1: 189768768 bytes, SHA-1 4fed0821240bc656ecce6977da5135cf21098ee2 (the build refuses any other dump, see rom.sha1)
# Unzip mkpsxiso v2.30 win64 into tools/mkpsxiso/mkpsxiso-2.30-win64/ (both EXEs) and armips v0.11.0 into tools/armips/.
python -X utf8 tools/build.py                          # -> build/m_kimi_o_tsutaete_en.cue + .bin
python -X utf8 tools/check.py                          # dump hash, rebuild and archive tests
python -X utf8 tools/release.py --version 1.0          # full release gate + Track 1 xdelta3 patch + zip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Nexus Interact's and is included only so
the translation can be checked against it. m [emu]: Kimi o Tsutaete is (c) 1996 Nexus Interact / DaZZ; this project is
not affiliated with them. Do not share patched discs.

Fonts: Comic Neue Bold (SIL OFL 1.1, see `docs/fonts.md`); dialogue and menu text uses the game's original font.

The translation and tooling were made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, and Gemini by
Google). Corrections are very welcome.
