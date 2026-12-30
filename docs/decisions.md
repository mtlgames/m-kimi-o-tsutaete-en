# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers for harness runs, given before the project started.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-29 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western order (given name first). |
| D2 | 2026-12-29 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-29 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-29 | Abbreviations | engine work first (default), abbreviate | The skill's default, not asked: full names and terms, engine work before shortening. |
| D5 | 2026-12-29 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). The Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-29 | Specs and plans | need approval, pre-approved | Pre-approved: carry on through every checkpoint. Never create a GitHub release or change the repo's visibility; the run ends at a built and verified release zip. |
| D7 | 2026-12-29 | Existing saves or savestates | - | None provided: build the debug tool. |
| D8 | 2026-12-29 | Review agent | claude, codex, opencode, antigravity | codex, through the skill's `review_agent.py` / `vqa.py`. |
| D9 | 2026-12-29 | Given name of 武蔵野 香 | Kaori, Kaoru | Kaori, an agent's default the user can overrule: no reading in the game or on the web, and Kaori is the usual reading of 香 alone for a girl. |
| D10 | 2026-12-29 | Fixed 6 px letters or proportional | keep the marker layout, proportional advance | Proportional (`tools/vwf.asm`), an engine choice under D4: the diary's 12 x 18 letters could not hold the Japanese. The game's own letter shapes stay; the marker build keeps the fixed advance. |
| D11 | 2026-12-29 | Words on the status panel | nouns (Academics, Athletics, Kindness..), short words | Short whole words, an agent's default under D4: the labels are 24 to 40 px wide, and the traits read as the two ends of a bar (Kind - Strict). |
| D12 | 2026-12-29 | Title subtitle 君を伝えて, school crest 翔 | redraw, keep | Kept, an agent's reading of D5: the first is part of a logo with no official English version, the second an emblem. The user can overrule. |
| D14 | 2026-12-30 | Lettering inside the background photographs | redraw all, redraw what the scene is about, keep all | Redrawn: the baseball scoreboard and the drama contest's sign. Kept: stall signs, the temple lantern and a shop sign, which belong to photographs of real places, and 神 on the back of a festival coat in Kamiya's pictures. An agent's reading of D5; the user can overrule. |
| D13 | 2026-12-29 | Kamiya's swimsuit joke 不感症 (m1_0741) | literal "frigid", milder joke | Milder, "are you made of stone or something?", an agent's ruling: the speaker is 15, so the sexual term is not carried over. The story reviewer asked for a stronger line three times; declined for this reason. |
| D15 | 2026-12-30 | Publish v1.0 | - | The user asked to publish and then clean up: repo public, GitHub release v1.0. Replaces D6's ban on releases for v1.0; a later release still needs the user's word. The defaults D9 and D12-D14 were not overruled and are listed in both READMEs. |
