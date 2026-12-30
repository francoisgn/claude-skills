<p align="center">
  <img src="docs/assets/banner.png" width="100%" alt="claude-skills banner: Clawd, the orange pixel mascot, stands in front of a wide wooden library full of books, holding a blue book and a green book, with a small stack of books at its feet; title claude-skills, tagline A library of skills, one plugin per family">
</p>

<h1 align="center">claude-skills</h1>

<p align="center">
  <strong>Reusable Claude Code skills and plugins, one plugin per family, in one marketplace.</strong><br>
  <sub>iOS App Store publishing · repository bootstrap and SEO · README house style · secrets hand-off · legacy repo cleanup · issues and local CI check · Agent Skills lint</sub>
</p>

<p align="center">
  <a href="https://buymeacoffee.com/francoisgn"><img alt="Buy me a coffee" src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00?logo=buymeacoffee&amp;logoColor=black"></a>
</p>

<p align="center"><sub>English &nbsp;|&nbsp; license <a href="LICENSE">MIT</a></sub></p>

<p align="center">
  <a href="https://github.com/francoisgn/claude-skills/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/francoisgn/claude-skills/actions/workflows/ci.yml/badge.svg"></a>
  <a href=".claude-plugin/marketplace.json"><img alt="Claude Code plugin marketplace" src="https://img.shields.io/badge/Claude%20Code-marketplace-D97757?logo=claude&amp;logoColor=white"></a>
  <a href="scripts/skill-lint.py"><img alt="Agent Skills spec, linted" src="https://img.shields.io/badge/Agent%20Skills-spec%20linted-111111"></a>
  <a href="scripts/skill-lint.py"><img alt="Python 3, standard library and PyYAML" src="https://img.shields.io/badge/Python-3-3776AB?logo=python&amp;logoColor=white"></a>
  <a href=".pre-commit-config.yaml"><img alt="pre-commit" src="https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit"></a>
  <a href="LICENSE"><img alt="license: MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

**TL;DR**

- 🟢 **The registry**: every skill that is not tied to one repository lives here, packaged as a plugin; a repository
  that needs it points here instead of keeping a copy (dotfiles installs the plugins with `install.sh`).
- 🟢 **Checked**: `skill-lint.py` holds every `SKILL.md` to the [Agent Skills spec](https://agentskills.io/specification)
  in pre-commit and CI; each plugin carries trigger cases for the native `claude plugin eval`.
- 🟠 **Cloud sessions** (claude.ai/code) do not see the plugins installed on a computer: add this marketplace and its
  plugins to the claude.ai account ([how](https://code.claude.com/docs/en/discover-plugins)), then start a new session.
- 🔴 **Never a secret here**: credentials come from the environment or the macOS keychain, at run time.

## What it does

<p align="center">
  <img src="docs/assets/inventory.png" width="100%" alt="Inventory of the registry: six plugin cards, app-publish (iOS app visuals, listing, site pages, TestFlight, App Store), repo-bootstrap (a new repository the house way: harness, README, visuals, SEO), readme (one README house style and a drift audit), secrets (keychain storage and KeePass hand-off, never in the chat), repo-hygiene (clean a legacy repo before archiving or publishing it), dev-workflow (clear issues, feedback triage, CI checks run locally), and the install command">
</p>

The same inventory, as text:

| Plugin | Skills | What for |
|---|---|---|
| [`app-publish`](plugins/app-publish) | `app-publish`, `app-onboard`, `appstore-visuals`, `appstore-listing`, `appstore-compliance`, `app-site-pages`, `app-device-build`, `testflight`, `appstore-release` | Publish an iOS app end to end: App Store visuals, listing texts, its public pages on the operator's site, device build, TestFlight and App Store through Xcode Cloud branch promotions, submission and release |
| [`repo-bootstrap`](plugins/repo-bootstrap) | `repo-bootstrap` | Bootstrap a repository the house way: Belayline harness, README to the standard, Excalidraw diagrams, header banner and social preview, discoverability (description, topics, website), labels |
| [`readme`](plugins/readme) | `readme-style` | One house style for every README (banner header, grouped badges, languages and license on top, visual + text, source map) and a drift audit across repositories |
| [`secrets`](plugins/secrets) | `secret-store` | Store a key or password in the macOS login keychain and hand it off as a password-less KeePass `.kdbx`; the value never enters the conversation |
| [`repo-hygiene`](plugins/repo-hygiene) | `archive-cleanup` | Clean an old work or legacy repository before archiving or publishing it: secrets and identifying data across the history, anonymisation, docs, checks, licence, history purge |
| [`dev-workflow`](plugins/dev-workflow) | `intent`, `feedback-triage`, `local-check` | Work on a repository with coding agents: a request turned into an issue an agent can work from, a batch of test feedback turned into labelled issues, one local command that runs what CI runs |

Skill collections read to shape these, and what was taken from each: [docs/REFERENCES.md](docs/REFERENCES.md).

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/functional-dark.svg">
  <img alt="How a skill reaches your session: an author writes or moves a skill into plugins/&lt;plugin&gt;/skills/&lt;skill&gt;/SKILL.md in this repository; on your machine, plugin marketplace add and plugin install (or the dotfiles install.sh) bring it in; in a Claude Code session a request matches its description and /plugin:skill runs its steps and scripts; pre-commit and CI lint every skill against the Agent Skills spec, and trigger evals check that the right skill fires" src="docs/diagrams/functional.svg">
</picture>

1. An author writes a skill, or moves one here from a repository, under `plugins/<plugin>/skills/<skill>/SKILL.md`.
2. Pre-commit and CI hold it to the Agent Skills spec (`skill-lint.py`), with tests, gitleaks and JSON/YAML checks.
3. On your machine, `claude plugin marketplace add` then `claude plugin install` bring the plugin in (dotfiles'
   `install.sh` does both for each Claude profile).
4. In a session, a request that matches a skill's description loads it; `/plugin:skill` calls it by name.
5. Trigger evals (`claude plugin eval`) check that the right skill fires and the others stay silent.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/diagrams/architecture-dark.svg">
  <img alt="What claude-skills is made of: in the repository, the marketplace file points to plugins/&lt;plugin&gt;/ (plugin.json, skills, tools, evals), each skill holds SKILL.md, references, scripts and assets; scripts/skill-lint.py and tests/ run in GitHub Actions pre-commit on every push and PR; docs/assets and docs/diagrams hold the images with their sources; outside, the Claude Code CLI installs, validates and evaluates the plugins, dotfiles install.sh drives it, and evals spend tokens on the Claude API" src="docs/diagrams/architecture.svg">
</picture>

| Part | Use | State |
|---|---|---|
| `.claude-plugin/marketplace.json` | the catalogue the CLI reads, one entry per plugin | 🟢 |
| `plugins/<plugin>/` | `plugin.json`, `skills/<skill>/` (SKILL.md, references, scripts, assets), `tools/`, `evals/` | 🟢 |
| `scripts/skill-lint.py`, `tests/` | spec lint and unit tests, run by pre-commit locally and in GitHub Actions | 🟢 |
| `docs/assets/`, `docs/diagrams/` | banner, social preview, inventory and these diagrams, each with its source | 🟢 |
| Outside | Claude Code CLI (install, validate, eval), dotfiles `install.sh`, the Claude API for evals | 🟠 evals spend tokens: by hand, not in CI |

## Quick start

```sh
claude plugin marketplace add francoisgn/claude-skills      # or a local clone: ~/Git/claude-skills
claude plugin install app-publish@francoisgn-skills         # same for repo-bootstrap, readme, secrets, repo-hygiene, dev-workflow
```

Skills are invoked as `/<plugin>:<skill>` (`/app-publish:testflight`, `/secrets:secret-store`), or by their
description. Installing copies the plugin into the profile's cache, pinned to its `version`: after an edit, bump the
version in `plugins/<plugin>/.claude-plugin/plugin.json`, then `claude plugin update <plugin>@francoisgn-skills` and
`/reload-plugins`.

## Features

### app-publish

- Start with a repository: `/app-publish:app-onboard <repo>` audits it (`tools/asc/repo-audit.py`), asks the open questions
  once, prepares the app config, the App Store Connect record, the promotion branches and the Xcode Cloud workflows.
- App Review: `appstore-compliance` keeps the age rating, categories, rights and review notes in a versioned
  `compliance.json`, compares it with App Store Connect and checks the app against the guidelines that cause rejections;
  `tools/asc/asc-preflight.py` is the go / no-go before a submission.
- Nothing the operator typed in App Store Connect is replaced silently: `fiche-diff.py` and `asc-compliance.py` stop on it.
- Public pages: an app config's `site.slug` gives its three listing URLs on the operator's site; `tools/asc/site-pages.py`
  checks they answer 200 and fills `fiche.json`, `asc-state.py` flags missing pages (skill `app-site-pages`).
- Several languages: one `fiche.<locale>.json` per App Store locale and `site.languages` for the pages; the tools and lanes
  work on all of them or on one, compare the locales with each other and guard hand-made edits per locale.
- Engines: `tools/asc/` (App Store Connect API, Python standard library + `openssl`, dry run by default) and
  `tools/fastlane/Fastfile` (fastlane 2.243.0+: device build, listing texts, screenshots, creative assets). TestFlight and the
  App Store are fed only by Xcode Cloud on branch promotions; nothing uploads a binary from the Mac.
- App configs live outside the plugin, one JSON per app in `~/.config/app-publish/apps/` (or `$APP_PUBLISH_APPS`);
  model: [`examples/app.example.json`](plugins/app-publish/examples/app.example.json).
- Built apps: `tools/asc/build-check.py` reads an `.app`, `.xcarchive` or `.ipa` (identity, version, SDK, privacy manifest,
  keys left empty, values per channel) before it is installed or submitted.
- Credentials from the environment only: `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_PATH` (or the `.p8` in
  `~/.appstoreconnect/private_keys/`), `ASC_KEY_P8` in CI.

### repo-bootstrap

- `tools/bootstrap.py` copies the templates with the project's values (README in the house style, header and social
  preview sources, Excalidraw diagram generator, labels), never overwriting a file, and completes
  `.github/repo-settings.json` with the description, topics and website that Belayline applies at merge.
- SEO checklist (name, description, topics, website, README opening, social preview, licence, releases): §4b of
  the skill.

### readme

- Rules: [`house-style.md`](plugins/readme/skills/readme-style/references/house-style.md) (profiles, header, social preview, badges,
  section names, visuals with text, source map, conditional blocks such as star history, languages); what was taken
  from other projects: [`inspirations.md`](plugins/readme/skills/readme-style/references/inspirations.md).
- Audit, standard library only: `plugins/readme/skills/readme-style/scripts/readme-audit.py REPO…` (one repository:
  every finding; several: the drift table), `--sitemap REPO` for the source map, `--stars N` for the star-history rule, `--seo` for the
  description, topics and website through `gh api` (D rules) and SVGs that a private repository cannot show in the
  GitHub iOS app (V6).
- Belayline projects keep `/readme-update` for the progress table and the architecture diagram.

### secrets

- One script, `plugins/secrets/skills/secret-store/secret-store.sh`: `put` reads the value from a pipe or a masked
  prompt into the login keychain; the `.kdbx` export has no master password and is meant to be imported into a
  protected vault, then deleted. macOS only (`security`).

### repo-hygiene

- `archive-cleanup` walks the whole history for secrets and identifying data (employer, customers, colleagues,
  internal hosts, product names), anonymises consistently, then purges the history with an orphan commit and a
  recreated GitHub repository. Destructive steps wait for the operator's approval.

### dev-workflow

- `intent`, `feedback-triage` and `local-check` work in any repository; when `.harness/` is there
  ([Belayline](https://github.com/francoisgn/belayline-agentic-harness)), they also follow its docs, labels and
  zero-tests guard.
- Nothing is created on GitHub before the operator has seen the text and the labels.
- `local-check` ships its script, [`local-check.sh`](plugins/dev-workflow/skills/local-check/assets/local-check.sh):
  one step per CI step, `--quick` / `--full`, result `OK`, `FAILED` or `INCOMPLETE` (a missing tool is never green).
- This is the only place where these three are edited: Belayline installs an unmodified copy, taken at a pinned commit.
  Each skill therefore keeps every file it needs in its own folder and links them by relative path.

## Source map

<!-- readme:begin sitemap -->
```text
README.md                — this page
LICENSE                  — MIT
.claude-plugin/          — the marketplace manifest: one entry per plugin
plugins/                 — one folder per plugin: .claude-plugin/plugin.json, skills/, evals/ (trigger cases), its tools
scripts/                 — skill-lint.py (spec check)
tests/                   — tests without network, run by pre-commit and CI
docs/                    — REFERENCES.md (skill collections read); images with their sources; diagrams/ (gen.py → .excalidraw → .svg)
```
<!-- readme:end sitemap -->

## Development

```sh
pre-commit install
pre-commit run --all-files     # JSON/YAML, ShellCheck, ruff, gitleaks, skill lint, tests without network
claude plugin validate . && claude plugin validate plugins/<plugin>
claude plugin eval plugins/<plugin> --tag trigger --ablation none --no-publish   # which skill fires (spends tokens)
node docs/assets/src/render.js "$PWD/docs/assets/src/banner.html" docs/assets/banner.png 2 1280x360   # banner 2560x720 (Playwright)
node docs/assets/src/render.js "$PWD/docs/assets/src/social-preview.html" docs/assets/social-preview.png 1   # link preview, uploaded by hand
node docs/assets/src/render.js "$PWD/docs/assets/src/inventory.html" docs/assets/inventory.png   # inventory: update with the plugins
plugins/readme/skills/readme-style/assets/diagram-tools.sh ~/.cache/excalidraw-tools   # once: Excalidraw export tools
python3 docs/diagrams/gen.py && EXCALIDRAW_TOOLS=~/.cache/excalidraw-tools python3 docs/diagrams/render.py docs/diagrams \
  functional functional-dark architecture architecture-dark   # diagrams: edit gen.py, never the .excalidraw or .svg
```

Trigger cases live in `plugins/<plugin>/evals/<case>/` (`prompt.md` + a `tool_used: Skill` grader: `fires` must
call the skill, `stays-silent` must not). Run them by hand after a description change: they spend tokens, so
not in CI. Format: [plugin evals](https://code.claude.com/docs/en/plugin-evals).

## Contributing

A skill joins the registry when it is useful outside one repository; a skill tied to one repository's data stays
there (the `agent-*` skills stay in dotfiles, next to `agents/registry.yaml`). Moving one here: copy it under
`plugins/<family>/skills/`, make its paths plugin-relative (`${CLAUDE_PLUGIN_ROOT}`; relative to the skill's folder when
that folder is copied alone, as in `dev-workflow`), add the plugin to
`marketplace.json`, delete it from the source repository and point there to this registry. Every change: a branch,
`pre-commit run --all-files` green, a version bump of the plugin, a trigger case in its `evals/` when a
description changes.

## License

[MIT](LICENSE). The skills read from other projects are credited in
[docs/REFERENCES.md](docs/REFERENCES.md); nothing was copied from them.

## Support

If these skills save you time, a coffee keeps them maintained. Bugs and ideas: [issues](https://github.com/francoisgn/claude-skills/issues).

<p align="center">
  <a href="https://buymeacoffee.com/francoisgn"><img alt="Buy me a coffee" src="https://img.shields.io/badge/Buy%20me%20a%20coffee-%E2%98%95-FFDD00?logo=buymeacoffee&amp;logoColor=black"></a>
</p>
