# Story reviewer brief - m [emu]: Kimi o Tsutaete

You read one chapter of a JP->English fan translation of a 1996 PlayStation high-school dating sim straight through, in story
order, the way a player meets it. Judge what line-by-line review (single lines, +-2 context) can't see. Read-only: no edits,
no git, no subagents, no commands. Everything you need is in this prompt. Your final message is the report.

## Inputs (below, in this prompt)
- Chapter: every line as `>> id | speaker | JP` / `EN`. Read all of it, to `## END - N entries`, before judging.
- Plot (who is who, late reveals), style reference (a voice row per character) and glossary.

## How the text works
- `{x00}` is the player's surname. `{x00}: (..)` is his thought. `{k}{n}` starts a page, `{n}` a diary paragraph.
- Lines after a choice are alternatives, one per option, not a sequence. Four heroines' versions of one school event can
  follow each other: the player sees one. Diary entries come in versions, from cool to warm; `reply` lines are the player's
  possible answers to an entry, each followed by the heroine's `response` to it.
- Room: a dialogue page holds about 135 letters (more pages are allowed), a choice or reply one line of about 52 letters, a
  diary entry about 250 letters, a response about 80 letters. Your suggestions must fit too. Plain ASCII only.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what stays
  coherent; nothing gives a later reveal away early. A response must answer its reply.
- Voice: each character sounds like the same person all chapter and matches their row. Name the line where a voice drifts.
- Emotion: anger, fear, grief and comedy beats are as strong as the Japanese; a running gag keeps its punchline.
- Accuracy only where a line breaks one of the above.
Vagueness, oddities and contradictions already in the Japanese are not issues. Report only what you would defend.

## Report (exactly these headings)
### Issues
#### Critical
(continuity break, reveal given away, wrong speaker)
#### Important
(voice drift or flattened, emotional beat lost, setup or callback dropped, joke dead)
#### Minor
(at most 8, the most useful ones; deferred to the polish pass)
Each a list item: `id - JP gist - problem - suggested EN`. Write `None.` under an empty heading.
### Fixes
One line per Critical and Important issue, the whole corrected entry with its codes, labels and pages, nothing left out:
`FIX id | full corrected English entry`
### Assessment
`ok` (no Critical or Important) or `issue`, then one sentence why, with N entries read.
