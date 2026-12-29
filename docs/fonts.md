# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| `tools/english.asm` | Two original 6×11 bitmaps drawn for this patch | Project licence | Yes | ASCII backslash and tilde | Replace the JIS Roman yen and overline |

The remaining text uses the font already present on the player's disc. No external font file is imported into the engine.
