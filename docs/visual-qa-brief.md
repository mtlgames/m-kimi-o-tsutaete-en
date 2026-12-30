# Visual-QA reviewer brief: m [emu]: Kimi o Tsutaete (PS1)

You review contact sheets from the English build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Some sheets come as a pair, English left and the original Japanese right, made with the same buttons at the same frames.
- `glossary.md`.

## Judge
Sheet kinds, by id: `text_` dialogue boxes only (cropped, in message order, one page per tile); `choice_` choice boxes;
`diary_` open diary spreads; `screen_<group>_` whole screens (menus, name entry, memory card, credits, long names).

An `issue` is any of:
- Japanese still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box or cursor brackets, a label;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a page ending mid-sentence, a one-word last line of a longer paragraph;
- an empty box where text belongs;
- a cursor or icon covering a letter; the diary's small character covering a letter; two choices joined on one line or
  under one cursor; text left over from the previous entry or screen; a credits or list line cut at a page edge;
  Japanese pixels left beside English;
- a name that differs from `glossary.md`; a misspelling or a missing word.

A defect that repeats across lines or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`.

Standing non-bugs, `ok`:
- a screen caught mid-fade or mid-scroll, a cursor mid-blink, the selected icon drawn larger or over its neighbour;
- anything the original's tile shows too (when you have the pair);
- the letter shapes: the game's own small font, whose letters touch slightly, and whose `...` is one narrow mark;
- the school crest 翔 and the subtitle 君を伝えて on the title screen stay Japanese for now (D12, an agent's reading of
  the owner's ruling D5, listed for the owner to confirm), and so do signs in photographs of real places: festival
  stalls, a temple lantern, a shop sign (D14, the same);
- diary paragraphs start with an indent, some blank lines are skipped, and the text runs from the left page to the top of
  the right page mid-sentence. The page's date above the text is the entry's, the bar at the top left is today's. In the
  tour the two dates and the entries are paired at random, so an entry about July under an October date is not a bug;
  the first lines answer an earlier reply and need not match the entry below;
- `text_` tiles are single messages out of their scene: the order, repeated lines and the changing speaker are not bugs;
- a `text_` page that is empty but for three small dots, one above the other in the middle: time passes. The original
  draws the same dots at the same place. A page with no dots at all is an issue;
- a sentence that runs on to the next page after "..." or a comma: the original breaks its pages there too. A page that
  stops in the middle of a sentence without either is an issue;
- "xxx" in Makuhari's lines (the original censors the same word) and Kagurazaka's "let's dancing!" (the original's own
  broken English);
- a word stretched with extra letters in speech, such as Akasaka's "hungryyy": the original stretches the same word;
- the character 神 on the back of a festival coat: part of the drawing of the character (D14);
- "MMMMMMMM" and "WWWWWWWW" are test names, eight wide letters each. They must fit, not make sense;
- only on `screen_jpsave_` sheets: the names うえの and こうすけ and the empty-slot words でーた / がないよ. These sheets load a
  save made by the Japanese disc, and the save itself stores those words. Any other Japanese there, or these words on
  any other sheet, is an issue;
- a save slot without data shows "Empty / Slot" with 10/1, 17:00 and 0, as the original does;
- on name entry the second page holds digits only, and names refuse digits and `AB` (`AB` sits after `Z` for blood type entry, matching the original). "→" moves to the given name. In
  `entry_noname` the fields are empty on purpose;
- memory card messages are forced for the test, so a message may not fit the action. The original has "YES" and "NO";
- in the gift menus of the diary no item name is drawn, as in the original;
- the player's name, such as "Ueno-kun.", alone on the last line of a diary paragraph: the page is narrow, and room is
  kept for a name of eight letters. For the same reason a line before the name may break early. Any other word alone on
  a paragraph's last line is an issue;
- the credits keep their lines' left indents, and blank rows between the parts are part of the scroll.

## Verdicts
One line per id in the chunk: `id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
