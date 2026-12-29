# Story reviewer brief - m [emu]: Kimi o Tsutaete

You read one chapter of a JP->English fan translation of a 1996 PlayStation high-school dating sim straight through, in story
order, the way a player meets it. Judge what line-by-line review (single lines, +-2 context) can't see. Read-only: no edits,
no git, no subagents, no commands. Everything you need is in this prompt. Your final message is the report.

## Inputs (below, in this prompt)
- Chapter: every line as `>> id | speaker | JP` / `EN`. Read all of it, to `## END - N entries`, before judging.
- Plot (who is who, late reveals), style reference (a voice row per character) and glossary.

## How the text works
- `{x00}` is the player's surname. `{x00}: (..)` is his thought. `{k}{n}` starts a page, `{n}` a diary paragraph.
- `-- ... --` lines are headings, read from the game's event data. `-- event .. --` starts a scene of its own, not a sequel
  to the one above. Several can be versions of one occasion (another heroine, another mood), of which the player sees one.
- `-- option 2 of 4 .. --` opens a branch: that option, then what it leads to, up to the next option or
  `-- whichever option was picked --`, where the branches meet again. Branches are alternatives, not a sequence. A line that
  several options lead to is repeated in each: it must fit all of them. A last option with nothing under it ends the event.
- `-- one of these, never two --` to `-- end of these --`: alternatives, each under what makes the game show it (her affection,
  his academics, chance). They don't follow each other. The same condition holds through the whole event, so follow each level
  from one such group to the next: "academics under 20" goes with "academics under 40", never with "academics 70 or more".
  Two chance groups are two throws. `nothing is shown`: at that level the scene goes straight on.
- `in the data, but the game never picks it`, `lines no event uses`: leftovers. Judge their wording, not their place.
- A diary entry comes in versions, the warmest first. Each `reply` is a possible answer of the player to any of them, and the
  `response` right under it is the heroine's answer to that reply.
- The same words often recur at several places. Judge each where it stands: a repeat may need other English there.
- Room: a dialogue page holds about 135 letters (more pages are allowed), a choice or reply one line of about 52 letters, a
  diary entry about 250 letters, a response about 80 letters. Your suggestions must fit too. Plain ASCII only.

## Judge, across the whole chapter
- Continuity: each line follows from the one before; setups, callbacks and references back are kept; who knows what stays
  coherent; nothing gives a later reveal away early. Check every reply against its response, and every option against its
  branch: the answer must fit what was said, and words it quotes back must be the words used.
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
(all of them; deferred to the polish pass)
Each a list item: `id - JP gist - problem - suggested EN`. Write `None.` under an empty heading.
### Fixes
One line per Critical and Important issue, the whole corrected entry with its codes, labels and pages, nothing left out:
`FIX id | full corrected English entry`
### Assessment
`ok` (no Critical or Important) or `issue`, then one sentence why, with N entries read.
