# Translator brief - m [emu]: Kimi o Tsutaete (PlayStation, 1996)

You translate part of the Japanese script of m [emu]: Kimi o Tsutaete into English for a fan patch. It is a high-school
dating sim: warm, funny, sometimes sad. The hero is an ordinary second-year boy who swaps an exchange diary with one woman.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Do all translation yourself; do not dispatch subagents. Never edit tools/, script/, glossary.md or docs/.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `docs/style-reference.md` - character voices and approved example pairs. Match these voices.
2. `docs/synopsis.md` down to "Chapters for the story pass", then `docs/synopsis/routeN.md` for your bank (ids `mN_...`):
   plot by slot, traps, wordplay. Don't give a reveal away early.
3. `glossary.md` rulings and style rules (first 25 lines), and `build/terms_<batch>.txt`: binding terms for the batch.

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker (empty)<TAB>box<TAB>limit<TAB>Japanese`, in story order. The speaker is written inside the text: `神谷「..`.
Hand-made line wraps are already joined. Lines after a choice are alternatives, one per option. Boxes:
- `dialogue`: pages of 3 lines, about 50 letters each: aim for up to 135 letters per page. `{k}{n}` starts a new page.
  Text wraps by itself. Add a page (repeating the label) rather than dropping content; keep the Japanese page rhythm otherwise.
- `choice2`, `choice4`, `reply`: ONE line, up to about 52 letters. If the player's name is in it, about 42.
- `diary`: 12 lines of about 24 letters, about 250 letters in all. No pages. `{n}` starts a paragraph (it costs the rest of
  that line). Three versions of an entry in a row differ in how warm she is.
- `response`: 4 lines of about 22 letters, about 80 letters in all.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order, one row per line. Plain ASCII: straight quotes, `...`, `--`.
- `神谷「text` -> `Kamiya: text`. No quotation marks around speech. Repeat the label on every page.
- `{x00}（text` -> `{x00}: (text)`: a thought, opened and closed on every page. `{x00}「text` -> `{x00}: text`.
- Narration without a label stays without one. A quoted choice keeps its double quotes, closed: `"Head for the town."`
- `{x00}` is the player's surname, up to 8 letters. {x00}君 -> {x00}-kun, {x00}さん -> {x00}-san, {x00}先輩 -> {x00}-senpai.
  Use it in a line's text only where the Japanese does. No a/an before it.
- A page `.{n}.{n}.` means time passes: copy it as it is. `{tab}` at the start of a line stays.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit --id m1_0252 "English text"`.

## Style
- Faithful: keep the information and order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt wordplay so
  the joke still lands (no translator notes).
- Natural spoken English. Restructure Japanese sentences; don't mirror them. Vary "you know" and "huh".
- Keep the speaker audible. Register markers must turn into English devices, not vanish. A line any speaker could have said
  is a mistake. Heat, sulking, panic and tenderness stay as strong as in Japanese.
- Japanese drops subjects: work out who does what from the neighbours before writing.
- Honorifics stay (-san, -kun, -chan, -senpai, -sensei). Western name order. Terms exactly as in the glossary. Never abbreviate
  a name or word to fit; rephrase. If a line can't fit without losing meaning, keep the meaning and report `LONG: id`.
- Lines that repeat across routes or seasons are different people talking: give each their own wording.

## Mistakes to avoid
- 巣鴨, 綾瀬, 国立, 神楽坂, 新橋, 九段, 辰巳 are women; 神保, 吉祥寺, 両国, 川崎, 幕張 are men.
- 遠足 is a class outing or day trip, not a picnic. 部活 is club practice. 委員会 is committee duty.
- Teacher 赤坂 is "Akasaka-sensei" when others name her. Her own 先生 is "I" or "your teacher", never "Teacher".
- センパイ alone is "Senpai", never "upperclassman" in address.

## Consistency
For a recurring name or term not in the glossary, pick a form, use it consistently, and report it.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
