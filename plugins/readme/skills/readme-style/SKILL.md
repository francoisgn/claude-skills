---
name: readme-style
description: Writes, restyles or audits a README in the operator's house style - header banner first, centered name and tagline, grouped badges, languages and license on top, every visual paired with text an agent can read, a source map kept in sync with the tree, canonical section names - and reports style drift across several of the operator's repositories. Use for "fais le README", "aligne le README sur les autres", "README drift", "harmonise les README", "ajoute une sitemap / carte du repo", "header du README", "badges", or before making a repository public. The content of a Belayline project (progress table, architecture diagram) stays with readme-update; this skill owns the look and the consistency.
argument-hint: "[repo path or README, several for a drift audit]"
---

# README house style

The README is read by three audiences: a human skimming on a phone, a contributor, and an agent arriving without
context. The house style serves all three: a recognisable header for the human, canonical sections for the
contributor, and **text for everything an image shows**, because an agent does not see the banner or the diagram.

Rules, templates and the reasons behind them: [references/house-style.md](references/house-style.md). Read it
before writing; it is the source of truth. Ideas taken from other projects, and those left out:
[references/inspirations.md](references/inspirations.md).

## Workflow

1. **Audit first.** `python3 ${CLAUDE_PLUGIN_ROOT}/skills/readme-style/scripts/readme-audit.py <repo>` (several repos: one table, the drift
   view). It lists every gap with its rule id (H1…, S1…). Add `--stars N` (from
   `gh api repos/OWNER/REPO --jq .stargazers_count`) so the star-history rule can be judged, and `--seo` for the
   repository's description, topics and website (rules G1–G4, house-style §9; the rules themselves are
   `/repo-bootstrap` §4b) and, in a private repository, for the images the GitHub iOS app does not load (V6). A G4 means `.github/repo-settings.json` was never applied: say so in the report.
2. **Pick the profile** (house-style §1): app, service/tool, library/harness, private/ops. The profile decides which
   header blocks and sections are expected; a private ops repo gets the short form, not a showcase.
3. **Read the facts, never recall them.** Badges come from the manifests and workflows (versions, licence SPDX id,
   workflow file names); the tagline and features from the code and docs; App Store links from the app config
   (`app-publish`). A badge that cannot be traced to a file or a live endpoint is not written.
4. **Write the header** from the template of the profile, then the sections in canonical order with canonical names.
   Keep the project's own prose: restyle, do not rewrite what is true and well written.
5. **Banner and social preview, one motif.** The banner (`docs/assets/banner.png`, behind the README's title) and
   the social preview (`docs/assets/social-preview.png`, the link preview on social networks and chats) share one
   motif and one name; sources in `docs/assets/src/` (`banner.html`, `social-preview.html`, the shared motif script),
   rendered by `${CLAUDE_PLUGIN_ROOT}/skills/readme-style/assets/render.js` (copied to `docs/assets/src/`): banner
   1280×360 at scale 2 (2560×720), preview 1280×640 at scale 1. A new repository: `/repo-bootstrap` writes both
   sources and the description, topics and website (its §4b, SEO). The banner stays light because the README carries the text; the preview stands
   alone, so it adds a larger title, the tagline, up to 3 capability chips and one optional extra (an install line, a
   mock-up). Template and sizes: house-style §2b, `assets/social-preview.html`. Look at both renders, and at the
   preview shrunk to 400×200, before committing. The preview is uploaded by hand (Settings → General → Social
   preview): say so in the report.
6. **Visuals with text.** Each banner, diagram or screenshot gets alt text that says what it shows, and the section
   carries the same information as text (list or table) next to it. A missing visual is an issue for the operator
   ("banner to make"), never an invented image. Diagrams (house-style §5b): a functional and a technical one in
   "How it works", Excalidraw look, sources and exports versioned in `docs/diagrams/`; missing ones are drawn now
   (`assets/diagram-tools.sh` builds the renderer). A progress table, when the project has milestones, follows §5c.
7. **Source map.** Between `<!-- readme:begin sitemap -->` and `<!-- readme:end sitemap -->`, one line per top-level
   entry; `readme-audit.py --sitemap <repo>` prints the entries missing or gone. Describe what a folder is for, not
   its file list.
8. **Belayline projects** (`.harness/` present): house-style §10 says who decides what; read it before touching
   the README. In short: the look is this skill's; the block between the `harness:` markers is the generator's
   (`/readme-update`), format and legend included; a private repository declares its PNG diagram and compact header in
   `.harness/config.json` instead of bending the README to `readme-check.py`. Add `--progress` to the audit.
9. **Verify**: the audit shows no 🔴, links and local images resolve, GitHub renders it (dark and light when the
   banner has two variants). Commit with the repository's conventions.

Report: profile chosen, gaps closed, gaps left with their reason, what the operator must supply or upload (social preview, screenshots,
translations).
