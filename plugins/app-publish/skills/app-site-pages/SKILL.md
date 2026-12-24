---
name: app-site-pages
description: 'Builds the public pages of one of the operator''s App Store apps on francois-g.com (repository francoisgn/francois-g.com) — /SLUG/ (presentation), /SLUG/assistance/ (support, FAQ) and /SLUG/confidentialite/ (privacy policy) — plus its card in src/data/apps.ts, from the app''s own repository, the way Crédit Immo (#11) and HFR β (#40) were made: read the app repo at a pinned commit, operator decisions, icon and visuals, content, checks, adversarial review, PR, 200 check after deploy. Use for "pages de l''app X", "support URL / privacy URL / marketing URL for App Store Connect", "page de confidentialité", "page d''assistance", "/app-site-pages"; the listing itself is appstore-listing.'
argument-hint: "<app repository owner/name> [slug]"
---

# /app-site-pages: an app's public pages

Step 2 of `/app-publish` (the URLs of the listing). Works in the site repository `francoisgn/francois-g.com`
(`~/Git/francois-g.com`): its `AGENTS.md` / `CLAUDE.md` and harness win over this skill (claim, lots, review,
merge). All paths below are relative to the site's root, except the scripts.

App: $ARGUMENTS. The HFR β files named below land with PR #42 (until it is merged, read them with
`git show feat/hfr-pages:<path>`). Models to read first, in this order: `src/data/hfr.ts`, `src/pages/hfr/*.astro`,
`src/data/creditImmo.ts`, `src/pages/credit-immo/*.astro`, `src/layouts/AppPage.astro`, the HFR β and Crédit Immo
entries of `src/data/apps.ts`; PRs #12 and #42 for the PR shape. The pages are **in French** (the apps are) unless the app config declares `site.languages`; code,
comments, commits, issues and PRs in English. App Store Connect is never touched from here: the app's own repository
(its listing issue) enters the URLs.

Scripts of this skill, run from the site's root: `S="${CLAUDE_PLUGIN_ROOT}/skills/app-site-pages/scripts"`.

| Script | Does |
|---|---|
| `$S/render-icon.sh <doc.icon> public/apps/<slug>` | Icon Composer render, 256 px 8-bit PNG; keeps `-dark` only when it differs |
| `$S/contrast.sh <text.light[0]> <text.light[1]> <text.dark[0]> <text.dark[1]>` | WCAG ratios of the gradient's text shades on the site's backgrounds; fails under 5:1 |
| `$S/shots.mjs <slug> "<app name>" <work dir>` | 12 page screenshots + home card, overflow check, `docs/screenshots/<slug>-*.jpg` |

## 0. Start

0. The app config (`~/.config/app-publish/apps/<app>.json`, `/app-publish`) gets `"site": {"slug": "<slug>"}`:
   the slug is the pages' path, and every tool derives the three URLs from it. Pages in several languages: add
   `site.languages` and `site.paths` (`/app-publish` § Several languages); each language has its three pages under its folder.
1. An issue with the intent and acceptance (as #40); if the support channel is undecided, a second issue
   `status: needs-decision` (as #41). `/claim <agent id>` comment with the plan; branch `feat/<slug>-pages` from an
   up-to-date `main`.
2. A work folder `~/agent-work/<YYYY-MM-DD>-francois-g.com-<slug>-pages/` (`chmod 700`, README first: status,
   files, delete-when), never `/tmp` for files that outlive one command.

## 1. Read the app repository (read only)

Pin one commit and cite everything as `path:line @ <sha>`: the commit of the build App Store Connect will link to
(the submitted build's tag or branch head), **confirmed by the operator**; a policy written from another branch can
describe behaviour the shipped build does not have. Never check out or edit the app's working tree (another
agent may use it): `git -C <app> fetch`, then `git show "<rev>:<path>"` and `git grep <pattern> <rev> -- <paths>`.
In zsh, **quote** `"<rev>:<path>"` (`$R:A…` is a zsh modifier). Copy files out with
`git archive <rev> <paths> | tar -x -C <work>/src`.

Find:
- **Listing texts** (name, subtitle, promotional text, description), validated by the operator: the app's listing
  issue, `fastlane/metadata/fr-FR/`, or the operator's brief. They are the source of the presentation page;
  do not reinvent them.
- **Icon**: the App Store build's primary icon, an Icon Composer document (`*.icon`; the asset catalog or the
  `ASSETCATALOG_COMPILER_APPICON_NAME` setting names it). A flat 1024 px render, opaque, for the touch icon
  (App Store visuals sources often have one).
- **Visuals**: App Store renders (screenshots) and creative assets (product page header, search results), their
  README (choices, captions) and whether they are final or placeholders.
- **Privacy facts**: delegate a read-only audit to a subagent (it reads a lot; you keep the conclusions). Brief it to
  return TRUE / FALSE / UNCLEAR with `path:line @ sha` for each of:
  hosts contacted (grep URL literals, `URLSession`, `WKWebView`, xcconfig base URLs) and what is sent to each, at
  launch vs on a user action, logged out too; credentials (what is stored, where: Keychain attributes, files);
  cookies; User-Agent; Referer; iCloud (entitlements file, `CODE_SIGN_ENTITLEMENTS`, `NSUbiquitousKeyValueStore`,
  CloudKit, iCloud Keychain `kSecAttrSynchronizable`) and the **defaults** of each option; local storage and what
  survives uninstall (Keychain does); notifications (APNs or local, background modes, when permission is asked);
  media loading defaults; uploads (metadata stripped?); permissions (usage strings, Face ID); dependencies
  (`Package.resolved`) and `PrivacyInfo.xcprivacy`; purchases, review prompt, sign-in; in-app support or feedback
  links; beta distribution (TestFlight internal or public link). Ask it also for "what the policy must NOT claim".
  It is a lead, not a source: **you** re-read the cited `path:line @ sha` behind every sentence you publish
  (policy, FAQ, corrected bullets). An UNCLEAR or unverifiable item gives no claim: leave it out, or ask the
  operator (HFR β: the image rehost host, set at build time, stayed unnamed).

Design docs (ADRs, lot specs) state intent; the **code at the pinned commit decides**. HFR β: the docs said
"password kept in the Keychain" and "settings synced by iCloud"; the code stored no password and had no iCloud
entitlement.

## 2. Operator decisions (ask, do not assume)

Ask with AskUserQuestion, each question standing on its own, a recommended option first:
- **Slug and URLs** (`/<slug>/`, `/<slug>/assistance/`, `/<slug>/confidentialite/`) if the issue does not fix them.
- **Support channel**, when you reach the support link: this repository's issue forms + relay to the app repo
  (Crédit Immo #19, `scripts/credit-immo-relay.sh`), or a direct link to a public app repository's issue forms.
  No email address in clear, ever (CLAUDE.md).
- **Every gap between the listing (or the brief) and the code**, with the evidence. The default the operator chose
  for HFR β: the site says what the code does, each corrected line marked in `src/data/<slug>.ts`, and the gaps
  are listed in the PR for the app's listing issue.
- **Hosts or data flows missing from the brief** (HFR β: the "Alertes Qualitay" service, called at every launch).

Record each decision on the issue it settles (comment, and the status label).

## 3. Graphics

- **Icon**: `$S/render-icon.sh <work>/src/…/<Icon>.icon public/apps/<slug>`. Set `icon.srcDark` only if the script
  kept a `-dark` file. Touch icon: the flat render, opaque (transparent corners turn black on a home screen),
  `sips -s format png -Z 180 <flat>.png --out public/apps/<slug>-touch.png`.
- **Renders**: screenshots 360 px wide WebP (`public/apps/<slug>/<n>-<name>.webp`, intrinsic `width`/`height`);
  a wide creative asset 1600 px (header) or 1200 px (search results):
  `sips -s format png -Z <px> <src>.png --out <work>/x.png && cwebp -quiet -q 82 <work>/x.png -o public/apps/<slug>/<name>.webp`.
  Only images already public or chosen by the operator; no capture with real members' data.
- **Gradient**: `from`/`to` from the icon (`icon.json` fill) or the app's brand colour, for decoration. Text shades:
  darker for light mode, lighter for dark mode, checked with `$S/contrast.sh` (all ≥ 5:1); note the ratios in the
  comment above `gradient`.

## 4. Content and setup

- `src/data/<slug>.ts`, same shape as `hfr.ts`: `app` (found in `apps.ts`, throws if missing), `pages`, `title`,
  `description`, `hero` (`title`, `lead`, `text`, `facts`), `gradient`, `features`, `screenshots` or `visuals`,
  `support` (`newIssue`, `faq` with the source of each answer in a comment), notes and `disclaimer`. A header comment
  names the sources (listing, app repo commit) and says App Store Connect links to these paths.
- `src/data/apps.ts`: `category: 'ios'`, `platform`, `status` chip while not released (e.g. « Bêta »),
  English `tagline` and `features` (the home page is in English), `language: 'French'` (printed as « The app and
  its site are in French »), `icon`, `screenshots` or `tiles`, `links` to the three pages, `appStore` only once
  the app is live (the badge appears by itself).
- Pages: copy the HFR β pages and adapt; do not edit the other apps' pages. A shared component made generic needs
  the operator's yes first.
- **Privacy policy**: dated; every sentence backed by the audit; one section per host or flow (what is sent, when,
  by default or on an action, to whom); what stays on the device and what survives uninstall; options and their
  defaults; what the app does not do; rights (CNIL) and contact (the support page). Sources in **JSX comments**
  `{/* … */}` above each section: HTML comments `<!-- -->` are shipped in the page.
- Pitfalls met:
  - an uppercase eyebrow turns « β » into « Β » (reads "B"): wrap the app name in `<span class="keep-case">`;
  - French guillemets take no-break spaces inside (`« … »`);
  - the privacy policy names the publisher in full, as the site's CLAUDE.md says (its decision on the
    publisher's name); the home page keeps the short form;
  - link targets with a trailing slash (`/<slug>/assistance/`); external links with `hreflang`;
  - the FAQ and the policy must agree with the presentation page's bullets.
- README: the `src/pages/<slug>/` row, `src/data/` row and screenshots row; CHANGELOG "Added" entry.

## 5. Check

1. `npm run check` (0 errors, warnings, hints), `npm run build`, `pre-commit run --all-files`.
2. Screenshots: install Playwright once in the work folder, not in the site
   (`mkdir -p <work>/node && cd <work>/node && npm init -y >/dev/null && PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm i playwright`;
   it drives the installed Google Chrome), then
   `npx astro preview --port 4329 --background && npx astro preview status`, wait until it answers
   (`until curl -sf -o /dev/null http://localhost:4329/; do sleep 1; done`), then
   `PLAYWRIGHT=<absolute work>/node/node_modules/playwright node "$S/shots.mjs" <slug> "<name>" <work>`.
   **Look** at the full pages (light and dark, 360 px and desktop); a look found the « HFR B » bug. Stop the
   preview server you started (`npx astro preview stop`).
   `$S/shots.mjs` writes the PR JPEGs only when no page overflows.

## 6. Review and PR

1. Self-review against `.harness/docs/LESSONS.md`.
2. Adversarial review by **another model** than the author (Agent tool, `model` set), read-only, given the
   commit, the app repo path and pinned commit, and the job: "the policy and FAQ claim nothing the code does not
   confirm and omit nothing material"; give it the code, not your conclusions. Verify each finding in the code,
   fix, one commit per round. At most three rounds (`/app-publish` § Retry bound; the site's harness rules win
   when stricter): a 4th only with the operator's go, after reporting what each round found.
3. Push and open a **draft** PR only with the operator's yes (the operator's own rule, stricter than the harness's
   "push early to a draft"). Body as #42: `Closes #n`, `Claim:`, Problem,
   Change, a "Listing vs code" table, **"Verified points"** (each claim → `path:line`), Tests with the screenshot
   tables (`blob/<branch>/docs/screenshots/…?raw=true`), Review, `Docs:` line, Left. Post the review verdict as a
   PR comment (table: finding, severity, outcome), even when negative. Every GitHub comment ends with the
   attribution footer and `Agent: <id>` (ESSENTIALS, work loop 6).

## 7. After the merge

- The deploy runs from `main`. Check: `python3 "${CLAUDE_PLUGIN_ROOT}/tools/asc/site-pages.py" <app>` → three `ok` per language
  (each page answers 200, no redirect followed). The apex `francois-g.com` answers 301 to `www`, and a path without its final
  slash 301 too: give the operator the `https://www.francois-g.com/<slug>/…/` URLs.
- Comment on the issue (PR, URLs, what is left), hand the URLs to the app's listing issue (through the operator:
  another repository), report the listing gaps there. The URLs then go into `fiche.json` with
  `site-pages.py <app> --fiche <fiche.json> --fill`, sent by `/appstore-listing`.
- Work folder: `Status: DONE`, then delete it once its "Delete when" holds.
