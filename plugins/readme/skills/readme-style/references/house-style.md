# README house style

Source of truth for `readme-style` and `readme-audit.py`. Rule ids (H1, S2…) are what the audit prints. Derived
from the operator's newest READMEs (Crédit Immo, HFR β, SoHo-agent-relay, gcp-inbox-butler, seed-box), audited on
2026-12-19 across 22 repositories.

Contents: §1 profiles · §2 header · §3 badges · §4 sections · §5 visuals and text (5b diagrams, 5c progress) ·
§6 source map · §7 conditional blocks · §8 language · §9 discoverability · §10 with Belayline: who decides what.

## 1. Profiles

| Profile | Examples | Header | Sections expected |
|---|---|---|---|
| **app** | iOS apps | full: banner, tagline + feature line, langs/licence line, badge table (3 rows), store links | Why, How it works, Features, Quick start, Source map, Contributing, License, Support |
| **service / tool** | relay, seed-box, inbox-butler, soho-monitor | full, badges in one centered row | Why, How it works, Quick start, Configuration, Source map, Development, Contributing, License |
| **library / harness** | belayline, claude-skills | full or compact, badges in one row | What it does, How it works, Quick start, Source map, Contributing, License |
| **private / ops** | dotfiles, butler, ops-shell, kb | compact: `# Name`, one-line purpose, no banner, no badge required | Source map, Install / Use, Secrets (where it applies) |

A repository with no code on its default branch (README only, work on another branch) gets one line saying where
the work is, nothing more: an empty showcase looks abandoned.

## 2. Header (public profiles)

Order is fixed; everything centered; nothing above the banner.

```html
<p align="center">
  <img src="docs/assets/banner.png" width="100%" alt="NAME banner: WHAT THE IMAGE SHOWS">
</p>

<h1 align="center">NAME</h1>

<p align="center">
  <strong>One sentence: what it does, for whom.</strong><br>
  <sub>key capability · key capability · key capability</sub>
</p>

<p align="center">
  <a href="https://buymeacoffee.com/HANDLE"><img alt="Buy me a coffee" src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00?logo=buymeacoffee&amp;logoColor=black"></a>
</p>

<p align="center"><sub>English · <a href="README.fr.md">Français</a> &nbsp;|&nbsp; license <a href="LICENSE">MIT</a></sub></p>

BADGES (§3)

> [!IMPORTANT]   ← only while not stable: one or two lines of status, links to TestFlight / issues
```

- **H1 banner first.** `docs/assets/banner.png`, wide: **2560×720** (a 1280×360 source at 2x; Belayline asks about 3:1); its twin is the social preview, §2b. Dark variant
  optional: `banner-dark.png` through `<picture>`. Its source, when there is one, is `banner.svg` or `banner.html`;
  `banner.jpg` only when the original image is a JPEG. One path for every repository: not `header.png`, `hero.jpg`,
  `docs/design/…`. The banner is preferred to an app icon (operator's choice): the icon lives inside the banner.
- **H2 centered `<h1>`** with the product name (not the repo slug when they differ; say the slug in the `<sub>`).
- **H3 tagline** in `<strong>`, one sentence; the `<sub>` line lists 3–6 capabilities separated by ` · `.
- **H4 languages and license line** right under the tagline: languages only when translations exist (§8); the
  license always, SPDX id, linked to `LICENSE`. The license badge may stay in the badge block as well; the audit
  accepts either a link to `LICENSE`/`COPYING` or a shields license badge, never a mere word or URL with "license" in it.
- **H5 status** as a GitHub admonition (`[!IMPORTANT]` early, `[!WARNING]` beta), never a bold paragraph; removed
  when the project is stable.
- **H6 support** (a repository with `buy_me_a_coffee: HANDLE` in `.github/FUNDING.yml`, i.e. every shared one):
  the coffee badge twice, the same flat badge as the others (never `for-the-badge`), linked to
  `https://buymeacoffee.com/HANDLE`: **top**, alone in a centered `<p align="center">` right above the languages
  and licence line; **bottom**, in the last section, `## Support`, centered too. Not in a badge row (no third
  copy). `FUNDING.yml` holds that one line. A `[!NOTE]` callout listing real costs only for volunteer projects
  (HFR β, Kadbix), after the status.
- **H7 TL;DR** right after the header: 3–5 bullets, RAG emoji allowed (🟢 strength, 🟠 limit, 🔴 never does).

## 2b. Social preview

The image GitHub shows when the repository link is shared. Same motif and same name as the banner, more content,
because it stands alone (the banner leans on the README under it).

| | Banner (`banner.png`) | Social preview (`social-preview.png`) |
|---|---|---|
| Size | 1280×360 source, rendered at 2x (2560×720) | **1280×640** exactly (scale 1), **under 1 MB** |
| Text | name + a short line | name ≥ 96 px, tagline ≥ 32 px, up to **3 stable chips** ≥ 22 px (traits, not an inventory) |
| Extras | none: the README carries them | up to two: how it works in 3 steps, install or try command, stylised mock-up |
| Margin | free | essentials ≥ 40 px from every edge |
| Test | renders in light and dark README | **readable shrunk to 400×200** (the hard rule: extras give way to it) |

- **SP1** `docs/assets/social-preview.png`, source next to it in `docs/assets/src/social-preview.html`, sharing the
  banner's motif script (one drawing, two layouts: subject on the right, text on a darkened left).
- **SP2** English, no secret, no personal data, no third-party logo or brand mark (naming a product in text is fine).
- **SP3** Uploaded by hand: Settings → General → Social preview (no API). The agent prepares the file and reports it.
- **SP4** Changes when the intent changes, not at every version. Private repositories: optional (no link preview).
- **SP5** No inventory: never the list of skills, plugins, features, versions or counts, which change all the time
  and leave a stale image in every link already shared. Show what stays true: what it is, how it is used (steps,
  command), stable traits (spec followed, licence, how it is tested).
- A new repository gets both sources from `/repo-bootstrap` (`banner.svg`, `social-preview.html`,
  `render-visuals.sh`). Otherwise: template `assets/social-preview.html`; renderer: `assets/render.js` (`node render.js "$PWD/<src>.html" <out>.png
  [scale]`).

## 3. Badges

- **B1 layout.** app: a centered `<table>` with rows `BUILD & SECURITY`, `STACK`, `PROJECT` (labels in `<sub><b>`),
  as Crédit Immo. Others: one `<p align="center">` row, at most 8 badges. Never bare Markdown badges on their own
  lines (left-aligned, one per line on mobile).
- **B2 every badge links to its evidence**: the CI badge to the workflow's runs page,
  `https://github.com/<owner>/<repo>/actions/workflows/<file>` (the results, never the YAML file), the manifest line,
  the licence file, the doc. A badge without a link is decoration.
- **B3 live where it can be**: CI = the workflow's own `actions/workflows/<file>/badge.svg` (one form for every
  repository, not the shields `github/actions/workflow/status` variant); release = `shields/github/v/release`;
  coverage only from a live source, never a hand-typed number.
- **B4 one spelling**: label `license` lowercase, value = SPDX id; `harness-Belayline-111111` **without a version**
  (a pinned version goes stale: Kadbix still said 0.5 at 1.0.0); CodeRabbit = `img.shields.io/coderabbit/prs/github/…`
  with `labelColor=171717&color=FF570A`; coffee = `Buy%20me%20a%20coffee-%E2%98%95-FFDD00?logo=buymeacoffee&logoColor=black`
  (H6 places it).
- **B5 style**: default flat, coffee included; `style=for-the-badge` only for the one call to action (a store
  link), never for a whole row.
- **B6** no star or download badge before there is something to show (§7).

## 4. Sections

Canonical names and order; a profile skips what does not apply, never renames. French READMEs use the right
column.

| # | English | French | Content |
|---|---|---|---|
| S1 | Why | Pourquoi | The problem, in the user's words |
| S2 | How it works | Comment ça marche | The functional and the technical diagram, each followed by the same in text (§5b); replaces "How it fits together", "Architecture" for readers |
| S3 | Features | Fonctionnalités | What it does today, not the roadmap |
| S4 | Quick start | Démarrage rapide | Exact commands, replayed |
| S5 | Configuration | Configuration | Optional |
| S6 | Source map | Carte du code | §6 |
| S7 | Progress | Avancement | When the project has milestones: the progress table of §5c, inside Belayline `harness:` markers when the harness generates it |
| S8 | Development | Développement | Checks, tests, tooling |
| S9 | Contributing | Contribuer | Points to CONTRIBUTING.md |
| S10 | License | Licence | Licence and credits, trademark if any |
| S11 | Support | Soutenir | Last section: the coffee badge, centered (H6); issues |

Synonyms the audit flags (S0): Getting started, Install (public profiles), Run your own, Démarrer → Quick start;
How it fits together, What it is made of → How it works / Source map; License and credits / and trademark →
License (credits go inside).

## 5. Visuals and text

The operator's rule: *a visual is easier for a human, but the text must be there for agents.*

- **V1** every image has alt text that states what it shows (not "screenshot", not "diagram").
- **V2** a diagram or composite image is followed, in the same section, by a list or table carrying the same facts
  (boxes → rows, arrows → verbs). The "runs on multiple harnesses" card grid is the model: the image for the eye,
  the sentence and the command below it for the agent.
- **V3** diagrams are SVG with a dark variant via `<picture>` (private repository: V6), sources versioned: §5b.
- **V4** screenshots show the current product; a screenshot that needs a device is an issue for the operator.
- **V5** app store visuals: once an app is live, an optional strip `docs/assets/store-strip.png` made from the
  App Store screenshots (appstore-visuals output), placed after the TL;DR. Regenerate it at each appstore-release,
  or leave it out: a stale strip is worse than none. Before release, the banner alone.
- **V6** private repository, read in the GitHub iOS app: every image is a plain `<img>` (or Markdown `![]()`) on a PNG or
  JPEG, never a `<picture>`. Tested in the app on 2026-12-22, same README and same PNG: `<picture>` stays a "?" box
  (relative path, `width="100%"` or absolute URL), a plain `<img>` and Markdown load. So: one 2x PNG of the light
  export, which has its own background and reads in dark mode too; the SVG (light and dark) and Excalidraw sources stay
  next to it. SVGs and GitHub's own workflow badges showed "?" boxes on 2026-12-19, not isolated from `<picture>` since:
  PNG and static shields badges (linked to the workflow's runs page, B2) stay the safe form. The rule holds for every
  Markdown page; the audit checks every tracked `.md` with `--seo`. Public repositories keep
  `<picture>` and SVG: both load in the app (checked the same day on this repository's README).

## 5b. Architecture diagrams, from the first commit

Every public profile (and a private repository with more than one component) gets two diagrams in "How it works"
as soon as it exists: `/repo-bootstrap` writes them, `readme-audit` flags their absence (D1). Drawing them early is
the point: they say what the project is before the code grows around a different idea.

| | Functional: `docs/diagrams/functional.svg` | Technical: `docs/diagrams/architecture.svg` |
|---|---|---|
| Answers | who does what, and how the product reaches them | what it is made of and what it talks to |
| Boxes | actors, steps of the user's path, checks along it | folders and files, CI, external services, other repositories |
| Title | `NAME: how … reaches / works for …` | `NAME: what it is made of` |

- **D1** both, each in a `<picture>` with its `-dark.svg` twin, each followed by its text (V2).
  In a private repository: a plain `<img>` on a PNG render of the light export (V6), the SVGs stay as sources.
- **D2** Excalidraw look: Excalifont, sketch strokes, fixed seeds, a pastel palette with dark twins; solid = in this
  repository, dashed = outside it, said in a note under the title. Name what changes generically (`<plugin>`,
  `<service>`): a diagram that lists every item is redrawn at each addition (same reason as SP5).
- **D3** Sources versioned next to the exports in `docs/diagrams/`: `gen.py` (layout as code; edit this, never the
  generated files), the scenes `NAME.excalidraw` and `NAME-dark.excalidraw` (they open on excalidraw.com), `render.py`,
  and the exports `NAME.svg` / `NAME-dark.svg` (Excalifont embedded, no external URL, marker
  `<!-- svg-source:excalidraw -->`).
- **D4** Rendering: the tools are not committed. `assets/diagram-tools.sh DIR` builds them once (npm, esbuild);
  then `python3 docs/diagrams/gen.py` and
  `CHROME=<chrome> EXCALIDRAW_TOOLS=DIR python3 docs/diagrams/render.py docs/diagrams NAME NAME-dark …`.
  Look at both renders before committing.
- **D5** Updated in the same PR as the change it describes.

## 5c. Progress table (when the project has milestones)

The format of HFR β's "Where we are": a date, a table with one row per step or milestone, a 10-cell bar, a legend,
then what is left with its issues.

```markdown
Progress on **2026-12-15**. One sentence on the phases; how a step's progress is counted; link to the roadmap.

| | Step | Scope | Progress | Lots done |
|---|---|---|---|---|
| 🟢 | 🧱 **0** · Foundations | Repository, CI, agent rules | `██████████ done` | — |
| 🟠 | 🏁 **M4** · Final version | Sync, notifications, App Store | `█████████░ 95 %` | 35 of 37 |
| ⚪ | 🧪 **M5** · Evolutions | Options not taken yet | `░░░░░░░░░░ 0 %` | 0 of 26 |

🟢 done · 🟠 in progress · ⚪ to do. What is left of M4: LOT-161 ([#216](…)), then LOT-165 ([#220](…)).
```

- **P1** the date of the figures in bold on the first line; the counting rule said once (a lot is done when its
  issue is closed as completed).
- **P2** Step = an emoji, the id in bold, ` · `, a short name; Scope = one line.
- **P3** Progress = a code span: 10 cells, `█` × floor(percent / 10) then `░`, a space, `N %` (`done` for a finished
  phase without lots). Lots done = `N of M`, or `—`. The state never contradicts the count: ⚪ only with 0 lots done,
  🟢 only with all of them; a step started with nobody on it stays 🟠. A step paused on purpose is `⏸ on hold`, added
  to the legend. `readme-audit.py` checks it.
- **P4** the legend line, then what is left of the current step, with issue links.
- **P5** read from the tracker, never typed from memory. Belayline project: `readme-progress.py` writes the block
  between its `harness:` markers, in its own format and with its own legend (§10); `readme-audit.py --progress` says
  when the block no longer matches the issues. Elsewhere: this format, a script or the agent counts the issues, the
  date says when.

## 6. Source map

Text-first map of the repository, for humans and agents (after VLC's "Source code sitemap").

````markdown
## Source map

<!-- readme:begin sitemap -->
```text
README.md        — this page
CONTRIBUTING.md  — how to contribute (issue, branch, checks, PR)
docs/            — design notes, ADRs, diagrams and their sources
scripts/         — maintenance scripts run by CI and by hand
src/             — the application code; start at src/main.swift
tests/           — unit and integration tests
```
<!-- readme:end sitemap -->
````

- **M1** markers present; one line per top-level entry that a reader needs (hidden files, lock files and
  generated output left out: `.github/` only when it holds more than CI).
- **M2** in sync: `readme-audit.py --sitemap` lists entries of the tree missing from the map and map entries gone
  from the tree. Descriptions are written by hand; a line says what the folder is *for* and where to start.
- **M3** one format everywhere: a `text` code block, `name — description`, names padded to one column. Not a table,
  not a `tree` drawing with box characters.

## 7. Conditional blocks

| Block | When | Why |
|---|---|---|
| Star history (star-history.com) | public repo with ≥ 25 stars | at 0 stars the chart is an empty flat line: it advertises that nobody came |
| Stars / downloads badges | same threshold, or downloads ≥ 100/month | same |
| Contributors wall | ≥ 5 outside contributors | a wall of one avatar reads as a solo project pretending |
| Store / TestFlight links | the link exists (app config) | "link coming" belongs in the status admonition, not in a badge |
| Language line | translations exist | §8 |

The audit (rule C1) flags a star history below the threshold when `--stars` is given.

## 8. Language

- Write the README in the language of its audience: English by default; French for a French-only product (Crédit
  Immo) or a private French repository (dotfiles, butler). Never mixed headings.
- Translations are separate files `README.<lang>.md`; the language line (H4) lists them, current language first,
  not a link: `English · Français`. Flags are not used (a flag is a country, not a language).
- A translation states the date or commit it follows; the audit (L1) flags a translation older than the README by
  more than 30 days.

## 9. Discoverability

The README is half of what search and link previews read; the other half is the repository's own fields. Rules and
how to choose the words: `/repo-bootstrap` §4b. The audit checks them with `--seo` (through `gh api`):

- **G1** a description, at most 350 characters, keywords in the first 160 (a private repository: description only).
- **G2** 5 to 15 topics on a public repository, at least one on a private one.
- **G3** the website is a product, docs or store page, or none; never the repository itself (`…#readme`).
- **G4** what `.github/repo-settings.json` declares is what GitHub shows; a difference means the settings job never
  applied it (Belayline: the `REPO_ADMIN_TOKEN` secret is missing), the operator's to fix.

## 10. With the Belayline harness: who decides what

A repository with `.harness/` has two checks: Belayline's `readme-check.py` (its README-STANDARD) and this audit. One
owner per subject; the other tool is configured, never satisfied by bending the README.

| Subject | Owner | What the agent does |
|---|---|---|
| Look: header, badges, sections, visuals, source map | this house style | nothing special: a public README in this style passes `readme-check.py` |
| Progress block between the `harness:` markers | Belayline, `readme-progress.py` | regenerate, never edit by hand, never convert to the §5c table, never relabel: 🔵 in progress and 🟠 in review are its words. The one-row-per-step format with a bar arrives there through Belayline #302 |
| Progress without the harness, or `readme.progress: false` | this house style | §5c |
| Diagrams | this house style (§5b) | Belayline accepts them as scene-only diagrams: `diagrams-render.py --stamp NAME` after each export |
| Private repository: PNG `<img>` (V6), compact header without badges (§1 ops) | this house style | declare it in `.harness/config.json`, below; never put the SVG, the `<picture>` or a decorative badge back to turn the check green |

```json
"readme": { "architecture": "any", "badges": false }
```

- **W1** `"architecture": "any"` in every private repository that shows a PNG: the default wants an `.svg` image.
  `"badges": false` for the ops profile only. Once the project's `readme-check.py` knows the key `header` (Belayline
  #322), the ops profile adds `"header": false`; before that version the key is refused as unknown.
- **W2** a disagreement this table does not settle is an issue in both repositories, not a choice made in one README.
