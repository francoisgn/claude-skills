---
name: appstore-visuals
description: Reference and method for the images of an App Store product page (screenshots, app preview videos, product page header, search results asset, icon, in-app event art) of one of the operator's iOS apps. Use when planning, producing, reviewing or uploading App Store visuals, when checking a set against Apple's rules before a submission, when the user says "/appstore-visuals", "captures App Store", "visuels de la fiche", "screenshots for the store", or asks what is allowed in a screenshot.
---

# /appstore-visuals

The reference is [`referentiel.md`](referentiel.md) (French, next to this file). Read it before
answering or producing anything: it holds Apple's specifications and review rules with their
sources, what is free, what the best product pages do, the house rules and the pre-submission
checklist. This file only says how to use it.

| File | Holds |
|---|---|
| `referentiel.md` | Apple's sizes and rules with sources, what is free, benchmark, house rules, checklist |
| `references/` | Graphic references: the three directions mocked up for Kadbix with the owner's verdicts (`README.md` there is the index). No image of another publisher is stored |
| `capture.md` | How to capture the real screens: Debug capture mode, simulator commands, checks |
| `gfx/` | Layout as data: `build.py`, `render.js`, `sizes.json` (Apple's sizes, dated), `themes/`, `examples/`, `FORMAT.md` (every key of a set file) |
| `scripts/benchmark.py` | Contact sheets of other apps' live screenshots |

Step 1 of the publication chain: `/app-publish:app-publish` gives the order, the gates and the shared tools.
Before: where the app stands (`asc-state.py`: screenshot sets, placements already there). After: the listing
texts (`appstore-listing`; captions, subtitle and keywords tell the same story), then the checks of
`appstore-release` before a submission.

## Rules

- **Apple's pages change** (new device sizes, new asset types). The reference is dated at its top.
  If it is more than three months old, or the task involves a device or asset it does not list,
  re-read the Apple pages it cites (sections 2 to 4) before relying on a figure, and update the
  reference in the same piece of work.
- Every statement in the reference carries its level of evidence (`[A]` Apple, `[B]`/`[C]`
  observed, `[S]`/`[V]` third party, `[CI]` Crédit Immo). Keep that marking when adding to it;
  never promote a third-party figure to a rule.
- The house rules (section 7) are the operator's choices, not Apple's. A point marked
  « à trancher » is asked, not decided.
- The screen shown in a screenshot is the real app, captured from the simulator with demo data.
  Never a recreated screen, never real personal data.
- Visuals are heavy binaries: not committed to git by default, archived per published version (reference,
  section 8). An app repository may decide otherwise (HFR β versions its published cards): ask at the start.

## Steps

1. **Scope**: which app, which version, which devices (iPhone, iPad, iPhone Duo, Watch, Mac),
   which languages, which assets (screenshots only, or also previews, header, search asset).
2. **State**: what is online today and what the project already has (its own `docs/app-store/`,
   capture scripts, demo mode). Crédit Immo is the reference implementation of the whole chain:
   its repository (private), `docs/app-store/VISUELS.md` and `design/appstore/README.md`.
3. **Look, then propose**: open `references/` (and take fresh sheets of the app's competitors with
   `scripts/benchmark.py`), then show the operator two or three directions as rendered sheets, not as words.
4. **Storyboard first**: a table, one row per image, in display order: role (promise, feature,
   proof, privacy), caption, screen shown, light or dark, composition (framed, full-bleed,
   close-up, spanning two images). Check it against the majority rule (more than half show the
   app in use, per device and per language) and the house rules. The operator validates the
   storyboard before any image is produced.
5. **Produce**: capture the real screens (`capture.md`), then lay them out with `gfx/`; reuse the project's own
   chain if it has one.
6. **Check**: open **every final image at full size**, one by one (a contact sheet hides a focus frame or a clipped
   clock): focus frames, status bar, empty panes, overlays, theme, real data. Then the reference's checklist
   (section 9), every language, every device; then the full
   verification of every placement against the local set, inherited placements included: `shots-check.py` compares the
   screenshots (content, order, state at Apple); the header and search assets are looked at in App Store Connect.
7. **Archive** the published set with its version.

## Graphics tool (`gfx/`)

Layout as data, rendered to the exact pixel size. One JSON file describes a set: theme, captures, and per
image a caption plus items (`shot`: a capture, framed or not; `loupe`: an enlarged area of a capture; `html`:
a free block such as the brand lockup; `wall`: a seeded backdrop of random strings). It also describes the header and search results assets with
Apple's safe area.

```sh
G="${CLAUDE_SKILL_DIR}/gfx"
npm install --prefix "$G" && npx --prefix "$G" playwright install chromium     # once per machine
python3 "$G/build.py" <set.json> --project <project root>                      # pages + manifest
node "$G/render.js" <project root>/build/appstore-gfx/<set>                    # png/ and planches/
```

- Output goes to `<project>/build/appstore-gfx/<set>/` (`png/`: final images, opaque, exact size;
  `planches/`: review sheets, safe area drawn). Never committed.
- `build.py` fails on a screenshot or asset size that is not Apple's (`sizes.json`, read on the date it carries:
  re-read Apple's pages when it is more than three months old) and on a safe area that differs from Apple's.
- `build.py` fails if half or fewer of the screenshots show the app in use (guideline 2.3.3: an image counts
  when it holds a `shot` or a `loupe`; `"in_use": true|false` on an image overrides), and prints the count.
- `render.js` fails if an image did not load or if a block marked `"safe": true` leaves the safe area.
- A theme is one CSS file in `gfx/themes/`: `nuit` (near-black, accent glow; an asset with `"class": "jaune"`
  flips to the brand colour), `jaune` (uniform template, frameless cards), `papier` (editorial, enlarged details, a
  capture spanning two images). A new art direction is a new theme, not a fork of the scripts.
- `gfx/examples/` holds one complete set per theme (`kadbix-nuit.json` with the header and the search asset,
  `kadbix-jaune.json`, `kadbix-papier.json`) to copy from; every key is in `gfx/FORMAT.md`. The set file of a real
  project lives in that project, not here.
- `loupe` coordinates are in pixels of the source capture; they move when the capture is retaken.

## Benchmark

```sh
python3 "${CLAUDE_SKILL_DIR}/scripts/benchmark.py" "Flighty" "Things 3" --country fr --out <work folder>
```

One HTML sheet per app with its live screenshots in display order, and `index.json`. Needs `itunes.apple.com` and
`is1-ssl.mzstatic.com` to `is5-ssl.mzstatic.com`; Apple answers 403 when calls come too fast (the script pauses
between apps, a refused app is run again later). Other publishers' images: a work folder outside any repository
(`~/agent-work/…`), never committed, never published, deleted after use.

## Upload

Part of the publication chain (`app-publish`). fastlane 2.243.0+ places the screenshots (`deliver`, size read from
the pixels, iPhone Duo included) and the two creative assets (`deliver` `creative_assets`, App Asset Library API).
Previews (videos) are placed by hand in App Store Connect.

```sh
P="${CLAUDE_PLUGIN_ROOT}/tools"
python3 "$P/asc/asc-state.py" <app>               # screenshot sets, placements, editable version?
# Screenshots: <dir> holds one folder per size (iphone-large/, ipad-13/, duo-outer/…), files sorted by name = order
(cd "$P" && fastlane screenshots app:<app> dir:<dir>)              # check (count 1-10, no alpha), nothing sent
(cd "$P" && fastlane screenshots app:<app> dir:<dir> apply:true)   # operator's OK first; replaces the locale's set
(cd "$P" && fastlane creative_assets app:<app> header:<png> search:<png>)              # check, nothing sent
(cd "$P" && fastlane creative_assets app:<app> header:<png> search:<png> apply:true)   # operator's OK first
```

- The version must be editable (`PREPARE_FOR_SUBMISSION` or rejected).
- Several languages: `dir:` may hold one folder per locale (`en-US/iphone-large/…`), all sent at once or one with
  `locale:es-ES`; a folder of sizes alone goes to `locale:`, or to the primary locale. Send the texts of a new language first.
- `screenshots apply:true` ends with `asc/shots-check.py <app> --dir <dir>`, which fails if an online image differs from
  the folder; it also runs alone (read-only) while the version is editable, and names the online locales it did not compare.
- `screenshots apply:true` deletes the locale's screenshots before uploading (`overwrite_screenshots`): send every
  size each time, never a partial set.
- An occupied creative placement is replaced only with `overwrite:true`, after the operator's OK: Apple replaces by
  delete then create, a failure can leave it empty. Compare with what is placed (file name, size, spec) first.
- After placing, the operator checks App Store Connect's preview on iPhone and iPad (safe area); creative assets
  are not in fastlane's HTML preview.

## Output

A review of an existing set is a table: image, what it shows, rule or house rule it breaks (with
the section of the reference), fix. Status in 🔴 / 🟠 / 🟢.
