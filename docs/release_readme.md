# m [emu]: Kimi o Tsutaete - English Fan Translation (v{VERSION})

Unofficial English fan translation of **m [emu]: Kimi o Tsutaete** (ｍ～君を伝えて～, PlayStation, Nexus Interact / DaZZ,
1996, `SLPS-00393`).

This archive contains only the `.xdelta` patch and this README. It contains no game data; you need your own Redump-verified
dump of the original Japanese disc. Do not distribute pre-patched disc images.

## Translation status

| Part | Status |
|---|---|
| Dialogue and story (all 4 heroine routes & endings) | Translated (100% of live lines, proportional font) |
| Exchange diary (entries, replies, backlog) | Translated (proportional word-wrapped layout) |
| Menus, shops, jobs, school map, system & memory card | Translated |
| Name, birthday & blood type entry | Translated (8-letter English surname & given name, A/B/O/AB blood types) |
| Graphics with text (buttons, tabs, profile cards, stage/scoreboard signs) | Translated (title subtitle 君を伝えて, school crest 翔, and small real-world photo signs kept Japanese) |
| Credits | Translated |

## Base disc (Redump)

Only **Track 1** (the data track) is patched. Keep your original `.cue` file and untouched audio Tracks 2–5 in the same
folder.

- **Redump entry:** `m [emu] - Kimi o Tsutaete (Japan)` (`SLPS-00393`)
- **Track 1 (source):** `m [emu] - Kimi o Tsutaete (Japan) (Track 1).bin`
  - {BASE}
  - MD5: `2098ef01b31afcf91bd483b111facb47`
- **Track 1 (patched):**
  - {PATCHED}
- **Audio tracks (unchanged):**
  - Track 2: 13,044,192 bytes, CRC32 `3B3C033C`, SHA-1 `b1131f7a769f555a0a6c17a4c742e0564bf3beb1`
  - Track 3: 16,809,744 bytes, CRC32 `121D5B9B`, SHA-1 `3a0f874da7436d10ffdc31b18cc311c5cf9b86be`
  - Track 4: 33,831,168 bytes, CRC32 `CE47A4D5`, SHA-1 `760818e686ab3625bbc3146a75c9e9ca4e304fa0`
  - Track 5: 42,296,016 bytes, CRC32 `719AB116`, SHA-1 `2b4bf600ae8686f2ea4b9856f746dce127d95957`

## How to patch

1. Copy your original 5-track Redump dump (`.cue` and all five `.bin` files) into a new folder.
2. Apply `m_kimi_o_tsutaete_en_v{VERSION}.xdelta` to `m [emu] - Kimi o Tsutaete (Japan) (Track 1).bin` using **Delta Patcher**
   or **xdelta3**:
   ```sh
   xdelta3 -d -B 189768768 -s "m [emu] - Kimi o Tsutaete (Japan) (Track 1).bin" m_kimi_o_tsutaete_en_v{VERSION}.xdelta "m [emu] - Kimi o Tsutaete (Japan) (Track 1) (EN).bin"
   ```
3. Replace `m [emu] - Kimi o Tsutaete (Japan) (Track 1).bin` with the patched file (keeping the exact filename referenced by
   your `.cue` sheet, along with Tracks 2–5).
4. Open the `.cue` file in your PlayStation emulator.

## Tested emulator & cold-boot note

- **Tested in:** PCSX-Redux (qa-3) with Japanese PlayStation BIOS (`SCPH-5500`).
- **Always cold-boot** the patched disc. Do not load savestates created on the Japanese disc (or an older patch version), as
  savestates hold old executable code and VRAM.
- Memory card saves (`.mcd`) created by the Japanese disc still load, but their stored player name and empty-slot text remain
  in Japanese as written by the original game.

## Known issues & translation notes

- **Heroine name reading:** 武蔵野 香 is rendered as **Kaori Musashino** (the game gives no furigana reading for 香).
- **Elements kept in Japanese:** The title screen subtitle `君を伝えて`, the opening school crest `翔`, small background
  signs inside real-world photographs (festival stalls, temple lantern, shop sign), and `神` on a festival coat remain
  Japanese.
- **Profile card zodiac signs:** The birth dates and zodiac signs on the heroine profile cards (including Kaori's Ophiuchus,
  Miyuki's Nov 22 Libra, and Takami/Mayumi's Virgo) match the 1996 13-constellation Ophiuchus zodiac used by the Japanese
  original.
- **Wording note:** One swimsuit joke by Kamiya (age 15) uses milder English phrasing than the literal Japanese.

## Credits & licence

- **Project repository:** https://github.com/mtlgames/m-kimi-o-tsutaete-en
- **Font:** Comic Neue Bold (SIL OFL 1.1) rendered into the title buttons and heroine profile cards; all dialogue and menu text
  uses the game's original 6x11 font with a custom proportional width engine.
- **Tools and translation:** MIT licence. m [emu]: Kimi o Tsutaete is (c) 1996 Nexus Interact / DaZZ. This is an unofficial
  fan project not affiliated with the copyright holders.
- **AI-assistance disclosure:** This translation and its build/QA tooling were produced with extensive AI assistance (Claude by
  Anthropic, Codex by OpenAI, and Gemini by Google). Bug reports and wording corrections are very welcome on GitHub Issues.
