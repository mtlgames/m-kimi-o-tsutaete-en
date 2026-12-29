# Translation reviewer brief - m [emu]: Kimi o Tsutaete

You review one part of a JP->English fan translation of a 1996 PlayStation high-school dating sim. Read-only: no edits, no
git, no subagents, no commands. Everything you need is in this prompt. The check tool already enforced ids, control codes,
width, glossary spellings, speaker labels and brackets: judge translation quality. Your final message is the report.

## Inputs (below, in this prompt)
- Pairs: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read all of it, to `## END - N entries`.
- Glossary, style reference (a voice row per character) and the route's plot.

## How the text works
- `{x00}` is the player's surname. `{x00}: (..)` is his thought. `{k}{n}` starts a page, `{n}` a diary paragraph.
- Lines after a choice are alternatives, one per option, not a sequence. Diary entries come in versions, from cool to warm.
  Each `reply` is the player's own line in the diary, each `response` the heroine's answer to it.
- Room: a dialogue page holds about 135 letters (more pages are allowed), a choice or reply one line of about 52 letters, a
  diary entry about 250 letters, a response about 80 letters. Your suggestions must fit too. Plain ASCII only.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, wrong subject, reversed meaning.
- Consistency: glossary names and terms; how people address each other.
- Jokes and wordplay that lost their punch; abbreviated names or terms; stock phrases that read awkwardly.
- Voice, against the style reference: quirks, register and emotional intensity must come through, not be flattened.
- Naturalness: stiff or translated-sounding English, wrong idiom.
Report only what you would defend with the Japanese in hand. An adapted idiom with the same meaning is not an error.

## Report (exactly these headings)
### Issues
#### Critical
(meaning reversed, broken grammar around {x00}, wrong speaker)
#### Important
(clear mistranslation, glossary inconsistency, a voice or emotional beat flattened, a dead joke)
#### Minor
(style; at most 10, the most useful ones)
Each a list item: `id - JP gist - problem - suggested EN`. Write `None.` under an empty heading.
### Fixes
One line per Critical and Important issue, the whole corrected entry with its codes, labels and pages, nothing left out:
`FIX id | full corrected English entry`
### Assessment
`Approved` or `Needs fixes`, then one sentence why, with N entries read.
