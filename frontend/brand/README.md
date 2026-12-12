# Lunarbit wordmarks

Six marks lettered for Lunarbit. The header uses **Selene Chancery** through
`frontend/Wordmark.tsx`; the other five are kept here in reserve. Nothing in this folder
is bundled or served by the site.

| Mark | File | Character | Best at |
| --- | --- | --- | --- |
| Selene Chancery (in use) | `selene-chancery.svg` | Written with a simulated broad-nib pen in a chancery italic: a swash L whose foot sweeps under the word like the lower limb of a crescent, a crescent moon for the i's dot, a t whose cross-stroke runs out like an orbit. Drawn from scratch, no typeface. | The header, and anything from 24 px up |
| Fell Royal | `fell-royal.svg` | Seventeenth-century Oxford punch-cut capitals, tracked wide over a double rule with a printer's crescent, like the title page of a lunar atlas. | Title pages, social cards, print |
| Royal Warrant | `royal-warrant.svg` | A flourished copperplate signature, its i crowned with a crescent. | Large sizes only: covers, splash screens, a sign-off |
| The Seal | `seal.svg` | The swash L standing in a thin crescent among stars, ringed by LUNARBIT and MMXXVI. | Avatars, stamps, an app icon (the centre alone at favicon size) |
| Fraktur | `fraktur.svg` | A chancery blackletter, regal and dense. | Bold headings and merchandise |
| Fell Italic | `fell-italic.svg` | A quiet seventeenth-century italic with a crescent i and an orbit hairline. | The most legible alternative at small sizes |

The browser tab icon (`frontend/public/favicon.svg`) is the seal's centre alone: the ivory swash L
inside a gilt crescent, on obsidian, so it reads on light and dark browser chrome.

Every mark is a set of paths in `currentColor`, so it takes the colour of the text around
it: theme ink in the console, black on paper, gilt if you set `color` to a gold. Each SVG
carries `role="img"` and an `aria-label`.

## Putting a reserve mark in the header

Copy the mark's `viewBox` and path data into `frontend/Wordmark.tsx`, or render the SVG
inline in its place. The header sizes the mark by height (40 px on desktop, 34 px on
phones), so a wide mark grows wider; the seal is square and reads best at 40 px or more.

## Rebuilding

The pen and the compositions live in `scripts/brand/`. To rebuild every mark and
`Wordmark.tsx`:

```bash
uv run --with shapely --with uharfbuzz --with fonttools \
  python scripts/brand/build_marks.py --fonts scripts/brand/fonts
```

Selene Chancery needs no font. The reserve marks outline these SIL Open Font License
faces; only glyph outlines end up in the marks, and no font file is shipped. Download each
`.ttf` from `https://github.com/google/fonts/tree/main/ofl/<folder>` into the fonts folder,
which Git ignores:

- IM Fell English SC (`imfellenglishsc/IMFeENsc28P.ttf`) and IM Fell Great Primer Italic
  (`imfellgreatprimer/IMFeGPit28P.ttf`), Igino Marini's revivals of the Fell types
- Monsieur La Doulaise (`monsieurladoulaise/MonsieurLaDoulaise-Regular.ttf`), Alejandro Paul
- UnifrakturMaguntia (`unifrakturmaguntia/UnifrakturMaguntia-Book.ttf`), J. "Mach" Wust
