# Set file format

One JSON file describes the visuals of one app in one language. `build.py` reads it; paths are relative to
`--project`. Complete examples: `examples/`.

## Top level

| Key | Required | Meaning |
|---|---|---|
| `theme` | yes | Name of a CSS file in `themes/` (`nuit`, `jaune`, `papier`) |
| `fonts` | no | `[{"family": "Inter", "pkg": "inter", "weights": [400, 800], "styles": ["normal", "italic"]}]`: `pkg` is an `@fontsource` package of `package.json`; `styles` defaults to `["normal"]` |
| `icon` | yes | Path of the app icon; `{icon}` in an `html` item |
| `images` | no | `{"key": "path"}` of other images; `{img:key}` in an `html` item |
| `captures_dir` | no | Folder the capture paths are relative to |
| `captures` | yes | `{"key": "file.png"}`: the real captures, named once |
| `series` | no | The screenshots (below) |
| `assets` | no | The product page header, the search results asset (below) |
| `_doc` | no | Free note, ignored |

## `series`

| Key | Meaning |
|---|---|
| `w`, `h` | Size of one screenshot in pixels. Must be a size of `sizes.json`, portrait or landscape; `"size_check": false` lifts the check (a size Apple added since) |
| `id` | Prefix of the PNG names, default `capture` (`capture-01.png`…) |
| `frames` | The images, in display order |
| `spanning` | Items placed over the whole strip, in strip coordinates (image *n* starts at `(n - 1) × w`): an element astride two images |

A frame:

| Key | Meaning |
|---|---|
| `caption`, `sub` | Caption (`<h1>`) and line under it (`<h2>`); HTML allowed (`<br>`, `<b>` for the accent word, `<i>`) |
| `kicker` | Rubric above the caption (`papier`) |
| `caption_style` | Inline CSS for this caption only (`top:230px`) |
| `items` | What the image holds, back to front |
| `in_use` | Forces whether the image counts as showing the app in use (default: it holds a `shot` or a `loupe`). Needed on images covered only by a `spanning` capture |

## `assets`

`id` (PNG name), `w`, `h`, `items`, and:

| Key | Meaning |
|---|---|
| `kind` | `header`, `search` or `universal`: size and safe area are then checked against `sizes.json` |
| `safe` | Apple's safe area `[x, y, width, height]`; drawn on the review sheet |
| `class` | Extra CSS class of the asset (`jaune` in the `nuit` theme) |
| `caption`, `sub`, `kicker` | As in a frame, seldom used |

## Items

| `type` | Keys | Draws |
|---|---|---|
| `shot` | `src`, `x`, `y`, `w`; `crop_top` (pixels of the capture hidden at the top), `device` (default `true`: device frame of the theme), `opacity` | A capture, whole width, height following its ratio |
| `loupe` | `src`, `x`, `y`, `w`, `h`; `cx`, `cy`, `cw` | The area of the capture starting at (`cx`, `cy`), `cw` wide, in pixels of the capture, enlarged to `w`; `h` cuts it |
| `html` | `html`; optional box `x`, `y`, `w`, `h`, `style`; `safe` | A free block using the theme's classes. With a box and `"safe": true`, `render.js` fails if its content leaves the asset's safe area |
| `wall` | `rows`, `cols`, `seed`, `style` | A backdrop of random strings, the same for the same seed |

Theme classes for `html` items: `nuit` has `hero`, `tags`, `sig`, `plus`, `note`, `lockup` (sizes follow the
block's `font-size`), `stack`, `head`, `kicker`, `bigkey`; `jaune` has `brand`, `list`, `foot`; `papier` has
`disc`, `big`, `sig`.

## What stops the build

- A screenshot or asset size that is not Apple's (`sizes.json`, dated: re-read Apple's pages when it is old).
- Half or fewer of the screenshots showing the app in use (guideline 2.3.3).
- A capture, icon or image that does not exist.
- In `render.js`: an image that did not load, a guarded block outside the safe area.
