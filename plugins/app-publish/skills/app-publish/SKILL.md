---
name: app-publish
description: Publishing one of the operator's iOS apps end to end — App Store visuals, listing texts, device build, TestFlight and App Store through Xcode Cloud branch promotions, submission and release. Use first for any "publish", "release", "TestFlight", "App Store", "fiche App Store", "mise en ligne", "soumettre à Apple", "/app-publish" request, or to know where an app stands in App Store Connect; it routes to the plugin's other skills (app-onboard for a repository not plugged in yet, appstore-visuals, appstore-listing, appstore-compliance, app-site-pages, app-device-build, testflight, appstore-release), whose shared tools are in the plugin's tools/ (asc/, fastlane/).
---

# /app-publish

The chain, its gates and the tools shared by the publication skills. Each step has its own skill; this one says
which, in what order, and what only the operator does.

## The chain

| # | Step | Skill | Engine | Who |
|---|---|---|---|---|
| – | A repository not plugged in yet: audit, questions, config, app record, branches, Xcode Cloud | `app-onboard` | `asc/repo-audit.py` (read-only) | agent prepares, operator answers and clicks |
| 0 | Where does the app stand? (App Store Connect and the app's pages on the site) | this one | `asc/asc-state.py`, `asc/site-pages.py` (read-only; `--fill` writes the local fiche) | agent |
| 1 | Visuals: storyboard, captures, layout, header and search assets | `appstore-visuals` | `gfx/` + fastlane `creative_assets` | agent produces, operator validates the storyboard and the upload |
| 2 | Listing texts: name, subtitle, description, keywords, URLs (from the app's pages, `site-pages.py --fill`) | `appstore-listing` | `fiche.json` + fastlane `metadata` | agent drafts, operator validates before sending |
| 2a | Public pages behind the URLs (presentation, support, privacy policy) on francois-g.com | `app-site-pages` | the site's Astro pages + `skills/app-site-pages/scripts/` | agent builds, operator validates push, PR and merge |
| 2b | What App Review asks: privacy, age rating, rights, categories, review notes, gaps in the app | `appstore-compliance` | `compliance.json` + `asc/asc-compliance.py` | agent proposes, operator validates; App Privacy by hand |
| 3 | Dev build on the operator's device | `app-device-build` | fastlane `device_build` + `devicectl` | agent, install after the operator's OK |
| 4 | TestFlight | `testflight` | promotion PR → Xcode Cloud, then `asc/asc-testflight.py` | operator merges the promotion |
| 5 | App Store: build, Nouveautés, submission, release | `appstore-release` | promotion PR → Xcode Cloud, then `asc/asc-release.py` | operator merges and confirms the submission |

TestFlight and the App Store are **never** fed by a local upload: Xcode Cloud archives, signs and uploads on the
promotion of the integration branch to the TestFlight branch, then of that branch to the App Store branch (branch
model A of the Belayline harness: `<integration>` → `beta` → `master`, merge commits). fastlane only does what
Xcode Cloud does not: listing texts, screenshots, creative assets, device builds.

Read [`references/lessons.md`](references/lessons.md) before producing or sending anything: each line cost a real
publication time. Apple's rules and their dates: [`references/apple-docs.md`](references/apple-docs.md).
Checking the app in a simulator from Claude Code Desktop:
[`references/claude-simulator.md`](references/claude-simulator.md).

## A new app, fast and the same every time

1. `/app-publish:app-onboard`: audit, questions asked once, app config with its `site.slug`, app record, branches,
   Xcode Cloud.
2. `asc-state.py <app>` (step 0): what is empty in App Store Connect, and whether the app's pages answer 200.
3. Pages missing → `/app-publish:app-site-pages` (2a); once deployed, `site-pages.py <app> --fiche <f> --fill`
   puts the three URLs in the fiche, then `/app-publish:appstore-listing` sends it.
4. `/app-publish:appstore-compliance` (2b) **before** the build to submit: its findings often need a new build.
5. Visuals, TestFlight, App Store: steps 1, 3 to 5; `asc-preflight.py <app>` is the go / no-go before a submission.

## Gates (never crossed without the operator's explicit OK in the conversation)

- Opening or merging a promotion PR (`beta`, `master`): the operator's call. An agent never opens one unasked.
- Sending texts or images to App Store Connect (`apply:true`), replacing a placed asset (`overwrite:true`),
  writing compliance fields (`asc-compliance.py --apply`), above all over a value already there (`--overwrite`).
- Submitting for review (`asc-release.py --submit`, typed confirmation), releasing a version, adding external
  TestFlight testers (Apple beta review).
- Installing on a physical device.
- Anything the app repository's own rules reserve (its AGENTS.md / CLAUDE.md win over this skill).

Everything else (reading state, drafting, dry runs, checks) is free.

## Retry bound (3 failed attempts at the same step, then the operator)

Free steps can still loop. **After three failed attempts at the same step**, stop before a 4th and report to the
operator: the step, each attempt (what changed, the error it ended on), and what you would try next. Their go
buys **one** more attempt; if it fails, report and ask again.

- Same step: the same skill step for the same app and target (version, page set), whatever the error or the
  override tried.
- What counts: a failed build (`app-device-build` step 3), a review round that still finds something to fix
  (`app-site-pages` § 6), a failed Xcode Cloud run after a promotion (`testflight`, `appstore-release`), an App
  Review rejection (`appstore-release`). A rerun after a network error or a timeout, with nothing changed, is not
  an attempt, up to three such reruns; a build, Xcode Cloud, review or App Review failure is never one.
- Count across sessions: commits, PR comments, the work folder's README. Not sure of the count → count high.
- No operator in the conversation (scheduled or delegated run): stop at the bound and leave the report in the
  work folder's README.
- When asking for a step that needs the operator anyway (a new promotion, a new submission), say which attempt
  it is: "attempt 2 of 3 after build 41 failed on …".
- The app repository's own bound wins when it is stricter (its AGENTS.md / CLAUDE.md, harness rules).

## App config (`~/.config/app-publish/apps/<key>.json`)

One file per app, outside this plugin (`APP_PUBLISH_APPS` overrides the folder; the operator's files are
versioned in dotfiles), no secret: `name`, `bundle_id`, `team_id`, `asc_app_id`, `repo`, `local_path`, `project`,
`scheme`, `configuration`, `primary_locale`, `devices` (`iphone`, `ipad`), `login` (the app has one), `fiche` and
`compliance` (paths of `fiche.json` and `compliance.json` in the repo), `site` (`slug` of the app's
pages on francois-g.com, `base` optional: the three listing URLs derive from it; both take several languages, below), `branches`
(`integration`, `testflight`, `app_store`), `xcode_cloud` (`testflight_workflow`, `app_store_workflow`: workflow
names in App Store Connect), `build_check` (optional, what a built app must contain, below), `allow_provisioning_updates`.
Start from `${CLAUDE_PLUGIN_ROOT}/examples/app.example.json`. Add an app only with
values read from its repository or App Store Connect, never guessed.

### Several languages

An app whose listing and pages exist in one language needs nothing here. For several:

```json
"primary_locale": "en-US",
"fiche": "docs/app-store/fiche.<locale>.json",
"site": {
  "slug": "demo-app",
  "paths": {"support": "support/", "privacy": "privacy/"},
  "languages": {"en": "", "fr": "fr/", "es": "es/", "zh-Hans": "zh-hans/", "ar": "ar/"}
}
```

- `fiche`: `<locale>` is written as is; one file per locale, named with Apple's code (`fiche.zh-Hans.json`), its `locale`
  field equal to the name. A folder works too (its `fiche.<locale>.json` files).
- `site.languages`: language → folder under `/<slug>/`; `""` is the root, the default language. A locale takes its exact
  key (`pt-BR`), else its language (`es-MX` → `es`); `zh-Hant` never gets the `zh-Hans` pages. Absent: French at the root.
- `site.paths`: the support and privacy pages, the same in every language. Absent: `assistance/` and `confidentialite/`.
- Every tool works on all locales, or one with `--locale es-ES` (fastlane: `locale:es-ES`). Quote a pattern in the
  shell: `'…/fiche.<locale>.json'`.

### What a build must contain

`build_check`, read by `build-check.py`. The bundle id, version, privacy manifest and signature are checked without it:

- `min_sdk`: oldest iOS SDK accepted, when an older one compiles but leaves features out.
- `info_plist_not_empty`: Info.plist keys filled from secrets. Their length is printed, never their value.
- `info_plist`: values expected per channel (`testflight`, `app_store`), for instance a channel name when both ship one
  bundle id. They are printed: nothing secret here, and no key of `info_plist_not_empty`.

A field left out is a yellow line, « no … in the app config »: that check did not run. Fill it, or know why it is empty.

## Credentials

App Store Connect API key, from the environment: `ASC_KEY_ID`, `ASC_ISSUER_ID`, and `ASC_KEY_PATH` or
`~/.appstoreconnect/private_keys/AuthKey_<ASC_KEY_ID>.p8` (set in `~/.zshrc.local`; CI: `ASC_KEY_P8`). Role App
Manager. Never print, paste or commit the key, its ID or the issuer ID (not in logs, PRs or comments). A missing
key is stored with `/secret-store`.

## Tools

```sh
P="${CLAUDE_PLUGIN_ROOT}/tools"
python3 "$P/asc/asc-state.py" <app> [--locale <l>]       # read-only: versions, empty fields, builds, groups, placements
python3 "$P/asc/asc-preflight.py" <app> [--locale <l>]   # read-only: go / no-go before a submission
python3 "$P/asc/repo-audit.py" <repo> [--draft-config]   # read-only: an app repository, before plugging it in
python3 "$P/asc/asc-compliance.py" <app> [--file <f> [--apply [--overwrite <field>]]]  # age, rights, categories, notes
python3 "$P/asc/fiche-diff.py" <app> --fiche <f> [--base <last sent>] [--locale <l>]  # read-only: live texts, manual edits
python3 "$P/asc/shots-check.py" <app> --dir <d> [--locale <l>]  # read-only: online screenshots = local folder?
python3 "$P/asc/fiche-check.py" <f> [--app <app>] [--locale <l>] [--partial]  # Apple's limits, URLs, keywords, locales compared
python3 "$P/asc/site-pages.py" <app> [--fiche <f> [--fill [--force]]] [--locale <l>]  # pages 200? fiche URLs = pages? fill empty ones
# <f>: a fiche.json, a folder, or a quoted pattern 'fiche.<locale>.json'
(cd "$P" && fastlane lanes)                              # device_build, metadata, screenshots, creative_assets
python3 "$P/asc/asc-testflight.py" <app> --commit <sha> [--what-to-test f.txt --apply]
python3 "$P/asc/asc-release.py" <app> --commit <sha> --version X.Y.Z [--whats-new f.txt] [--submit]
python3 "$P/asc/build-check.py" <app> <.app|.xcarchive|.ipa> [--channel testflight|app_store] [--version X.Y.Z] [--build N]
```

- `asc/` is standard-library Python plus `openssl` (ported from Crédit Immo's `scripts/release/`); dry run by
  default, writes only with `--apply` / `--submit`.
- fastlane (Homebrew, `Brewfile`) needs 2.243.0 or later for `creative_assets`. The Fastfile lives here, never in
  an app repository (a new tool in a repo needs its own decision record).
- Work files (fiche drafts, builds, logs, data backups) go in `~/agent-work/<date>-<repo>-<topic>/` with its
  README, never in the repo or `/tmp`.

## What the API cannot do (checklist for the operator, in App Store Connect)

Creating the app record, App Privacy questionnaire (publish), agreements and EU trader status, App Review contact and
demo account (typed by the operator, never through a file), adding in-app purchases to a submission, export compliance when
`ITSAppUsesNonExemptEncryption` is not set in the build, reading Apple's messages.

## Output

A status table per step: 🟢 done and verified, 🟠 to do or waiting for the operator, 🔴 blocking; with links to
App Store Connect (`https://appstoreconnect.apple.com/apps/<asc_app_id>/...`) and to the PRs.
