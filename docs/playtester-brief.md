# Playtester brief - m [emu]: Kimi o Tsutaete (PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (`build/m_kimi_o_tsutaete_en.cue`), a session dir of your own (`work/playtest/<name>`), and a goal.
- Your session is already initialized at step 0000 (verified on this build). Continue calling `play.py` on it.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes below, `glossary.md` for binding names and terms, and `docs/decisions.md` for accepted rulings (D12: title subtitle 君を伝えて and school crest 翔 stay Japanese; D14: small real-world photo signs and 神 on a festival coat stay Japanese; D13: Kamiya's milder swimsuit joke; D9: Kaori Musashino).
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION circle                             # confirm, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION down circle --gap 45 --wait 90     # move cursor & confirm
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 180 --every 60  # dialogue pages + sheet
python -X utf8 tools/skill.py play.py SESSION --wait 180                         # wait for fade / scene load
python -X utf8 tools/skill.py play.py SESSION --back 2                           # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path (and contact sheets when `--every` is used). Read that PNG, then decide the next press.
Never read a PNG in the same batch of tool calls as the command that makes it.
- **Buttons (PS1):** `circle` (confirm), `cross` (cancel / backspace in name entry), `start` (skip logos/opening, confirm name/birthday/blood type), `up`, `down`, `left`, `right`, `l1`, `r1`, `square`, `triangle`.
- **Spacing presses:** PS1 menus drop rapid presses. Use `--gap 45` or more between menu presses, and `--wait 90` to `--wait 180` after confirming a screen transition or memory card read.
- **One to four presses per call.** Batch presses only on a screen you understand; on a new screen, press once and look.
- **Typed text:** if a dialogue box is still typing, call again with `--wait 90`. Pressing `circle` while typing finishes the page instead of advancing.
- **Long dialogue / cutscenes:** batch `circle` presses with `--gap 150` and `--every 50` so every page appears on a contact sheet; read every sheet. Size the batch to stop inside the scene so extra presses don't pick a choice by mistake.
- **`--back` overwrites shots:** note any issue before undoing.
- **Stuck** (same screen 3 calls in a row after different inputs): try `cross`, `start`, `--wait 180`, then `--back` and take another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (outside the accepted D12/D14 exceptions); garbage or missing glyphs; text clipped by or spilling out of its box; a line cut mid-word, a page ending mid-sentence without `...` or comma, a one-word last line on a longer paragraph (except the player's name in the narrow diary column), an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md` (note: Kaori Musashino, Takami Kamiya, Miyuki Haneda, Mayumi Akasaka), a menu label that doesn't say what the option does, a choice whose answer doesn't match the question, a player name missing or garbled after name entry or save/load.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Genre notes (m [emu]: Kimi o Tsutaete)
- **Boot & Opening:** `start` skips the Nexus Interact logo and opening sequence to reach the title screen ("Press Start" -> New Game / Continue).
- **Name / Birthday / Blood Type Entry:** On Name Entry, `circle` types the highlighted letter, `cross` deletes, `r1` switches between the letters tab and the digits tab (names refuse digits), `→` moves from Surname to Given Name, and `start` confirms the screen. On Birthday and Blood Type screens, select digits/type with D-pad + `circle` and confirm with `start`.
- **Daily Schedule:** Top bar shows date, weekday, action caption, and money. Bottom icons (left/right + `circle`) open: School Map, Study, Exercise, Rest, Part-Time Job, Gift Shop, Profile Card, Exchange Diary, System Menu (Save / Load / Return to Title). `r1` (or `l1`) toggles between the **Stats** and **Traits** tabs on the status panel.
- **Exchange Diary:** Opens to a two-page spread. Read pages with `circle`; on the reply screen choose how to reply (Reply / Give Present / Ask on a Date) and pick a response or date spot.
- **Memory Card (Save / Load):** "Checking the Memory Card" or saving/loading takes ~150–300 frames; use `--wait 240` rather than assuming a freeze.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: `blocker` (freeze, can't progress), `text` (Japanese, overflow, garbage,
wrong name), `wording` (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
