# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/english.asm` | Three original 6×11 bitmaps drawn for this patch | Project licence | Yes | ASCII backslash and tilde; straight double quote | Replace the JIS Roman yen and overline, and the font's closing quote, which also opened every quoted choice |
| `tools/gfx_rows.py` (`TINY`) | Tiny letters drawn for this patch | Project licence | Yes | "Stats" and "Traits" on the small tabs | - |
| `fonts/ComicNeue-Bold.ttf` | Comic Neue, https://github.com/crozynski/comicneue | SIL OFL 1.1 (`fonts/ComicNeue-OFL.txt`) | Yes | Profile cards, title buttons | Rendered into the pictures; the font file itself is not in the patch |

All other text uses the font already on the player's disc: `tools/layout.py` moves its half-width letters to the left of
their cells and narrows the hyphen, and `tools/gfx.py` draws the menu buttons with the same letters.
