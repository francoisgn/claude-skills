# Graphic references

Images to look at before proposing an art direction. Private reference only: `benchmark/` holds other
publishers' App Store screenshots, never to be published or reused.

## `directions/`: the three directions mocked up for Kadbix (2026-12-14 to 2026-12-15)

Each is a set file of `gfx/examples/` and a theme of `gfx/themes/`: render it again with the commands of `SKILL.md`.

| Image | Set and theme | What it shows | Owner's verdict |
|---|---|---|---|
| `nuit-serie.jpg` | `kadbix-nuit.json`, `nuit` | Near-black, accent glow, brand-only first image, framed device, close-ups ringed in the accent colour, closing statement | **Chosen** for the screenshots |
| `nuit-gros-plans.jpg` | image 4 of the same set | Two close-ups and a "+" instead of a framed screen: the way out when the only capture cannot be shown whole | Kept after the framed version was rejected |
| `entete-jaune.jpg`, `recherche-jaune.jpg` | same set, assets with `"class": "jaune"` | Brand-colour header and search results asset: giant mark bleeding off the edge, backdrop of random strings, lockup and headline inside the safe area, one sharp phone | **Chosen** for both assets |
| `entete-nuit.jpg`, `recherche-nuit.jpg` | same assets without the class | The same compositions on the dark background | Not chosen: less visible in a results list |
| `jaune-serie.jpg` | `kadbix-jaune.json`, `jaune` | Strictly uniform template, brand-colour background, bold caption, frameless card: the most legible as a search thumbnail | Not chosen |
| `papier-serie.jpg` | `kadbix-papier.json`, `papier` | Editorial: serif caption on the left, rubric pill, enlarged details, one capture spanning images 6 and 7 | Not chosen |

What the owner's feedback taught (also in `referentiel.md`, section 7):

- A header or search asset made of a small lockup and two faded phones was judged "not worked enough, not
  impactful". What fixed it: one oversized brand element bleeding off the canvas, a textured backdrop, one sharp
  phone instead of two faded ones, a headline large enough to read at thumbnail size, a close-up of the one
  number that sells the screen.
- A capture taken at an accessibility text size, cropped into a device frame, was judged "raté". Show it as
  close-ups, or retake it.
- The series and the two assets need not share a background: the dark series under a brand-colour header and
  search asset was preferred to one colour everywhere.

## `benchmark/`: twenty live iPhone sets, French App Store, 2026-12-14

One contact sheet per app, the screenshots in display order (Copilot Money: US store). Analysis and counts:
`referentiel.md`, section 6.2. Retake them with `scripts/benchmark.py`.

| Family | Sheets | Look for |
|---|---|---|
| Most downloaded | `chatgpt`, `gemini`, `claude`, `revolut`, `duolingo` | Uniform template, captions of two to five words, everything translated, no Apple distinction. `claude` and `revolut` open on a brand image without interface; `revolut` puts legal notes at the foot of every image |
| Apple award winners | `flighty`, `tiimo`, `gentler-streak`, `crouton`, `bears-gratitude`, `capwords`, `tide-guide`, `moonlitt`, `not-boring-camera`, `play`, `things3`, `strava` | Distinction on the first or second image, composition that changes from image to image, elements spanning two images (`capwords`, `tide-guide`), close-ups (`flighty`, `not-boring-camera`), privacy or press image at the end |
| Finalists and others | `structured`, `copilot-money`, `halide` | `structured`: tilted device spanning two images; `copilot-money`: rubric above each caption; `halide`: a set left to age |
| What not to do | `strava`, `tide-guide` | `strava`: a German word and Spanish screens on the French store; `tide-guide`: a typo in a caption |

The twelve screenshots the owner took of the App Store on an iPhone Duo (mixed portrait and landscape sets,
photo headers, an asset replacing screenshots in search) are described in `referentiel.md`, section 6.1; they are
not stored here.
