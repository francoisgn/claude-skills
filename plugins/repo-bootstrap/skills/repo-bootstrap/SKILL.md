---
name: repo-bootstrap
description: Bootstrap one of the operator's repositories the house way — Belayline harness, README to the standard (centred header image, badges, status line, RAG TL;DR, Excalidraw architecture diagram light and dark in Excalifont, progress block, quick start, development, contributing), hand-written header banner and GitHub social preview rendered with headless Chrome, discoverability (description, topics, website, SEO checklist), review services (CodeRabbit, opt-in AI review on the owner's own credentials), area labels, first checks. Use for "bootstrap ce repo", "nouveau repo", "mets le repo au standard", "header et social preview", "description et topics", "SEO du repo", "ajoute CodeRabbit ou l'AI review au repo", "/repo-bootstrap". Not for updating the harness of a repository that already has it (that is /harness-update).
---

# /repo-bootstrap

Brings a new (or bare) repository to the operator's standard in one branch and one draft PR. Reference repository
for the result: `francoisgn/gcp-inbox-butler` (README, `docs/diagrams/`, `docs/assets/`).

`P="${CLAUDE_PLUGIN_ROOT}"` below: `tools/bootstrap.py` copies `templates/` into the repository with the project's
values filled in, never overwriting a file that exists.

## 0. Gather (ask only what the repository does not already say)

| Value | Source | Example |
|---|---|---|
| name, owner, integration branch | `git remote get-url origin`, default branch | `demo-tool`, `francoisgn`, `main` |
| language, licence | the brief; `LICENSE` | English for a public repo, `Apache-2.0` |
| tagline (one line, what it is) and promise (what it guarantees) | the brief | `a Gmail toolkit for AI agents` / `never sends, never deletes` |
| kicker (status dot text) | short, two words with ` · ` | `inbox · guarded` |
| four items: TL;DR, banner lines, preview menu | the brief | the four things that matter, worst risk last; stable promises, never an inventory that changes (house style SP5) |
| command and its `ok` line | the product's own first command | `demo-tool check` / `3 checks passed` |
| Buy Me a Coffee handle (shared repositories) | the operator; `.github/FUNDING.yml` if present | `francoisgn` → `--coffee`: `FUNDING.yml` and the badge top and bottom (house style H6) |
| accent colour of the mascot | operator, default Claude orange `#d97757` | |
| description (SEO) | the brief: one sentence, what it does and for whom, main keywords in the first 160 characters, 350 max | `Gmail toolkit for AI agents: read, label and draft, never send.` |
| topics (SEO) | 5 to 15 terms people search for: domain, technology, use; prefer topics already in wide use (§4b) | `gmail`, `ai-agents`, `mcp`, `python` |
| website | the product's page, docs or App Store page; none rather than the repository itself | `https://example.com/demo` |

No personal data anywhere: no address, IP, host, token, mailbox, client. Tests and examples use `example.com`.

## 1. Branch

From the up-to-date integration branch, a `claude/<topic>` (or `chore/bootstrap`) branch. Never push the
integration branch, never force-push, never `--no-verify`.

## 2. Belayline harness

If `.harness/` is missing: clone the harness at the wanted tag next to the repository and sync it
(the harness's `docs/ADOPTION.md` is the source of truth):

```sh
git clone --depth 1 --branch vX.Y.Z https://github.com/francoisgn/belayline-agentic-harness.git ../belayline
../belayline/scripts/harness-sync.sh --target .
```

Then fill what belongs to the project: `.harness/config.json` (`language`, `integration_branch`,
`protected_branches`, `branch_types`, `readme` items), the "The project" part of `CLAUDE.md` (paths table, build and
tests, conventions, branches and CI), the "Harness overrides" section of `AGENTS.md` (each deviation with its
reason), `scripts/local-check.sh` (`/local-check`), the CI workflow replaying `pre-commit run --all-files` plus
gitleaks over the full history, actions pinned by full SHA with the tag in a comment.

## 3. Templates

```sh
python3 "$P/tools/bootstrap.py" --target . --name <name> --owner <owner> --branch <branch> \
  --tagline "…" --promise "…" --kicker "…" --item "…" --item "…" --item "…" --item "…" \
  --command "…" --command-ok "…" --description "…" --topic … (5 to 15) [--homepage https://…] [--accent "#rrggbb"] [--license Apache-2.0] [--status "…"] [--coffee <handle>] \
  [--ai-review api|claude-code|subscription --review-author <login>] --dry-run
```

Read the dry run (`write` / `skip`), then run it without `--dry-run`. It writes:

| File | What to finish by hand |
|---|---|
| `README.md` | the skeleton of the standard: replace every `TODO`; badges for the real stack (language and version, main API, protocol) in the same shields.io style; a "Part / Use / State" table with RAG states; one `###` per feature in Quick start with a command and its output |
| `docs/diagrams/gen.py` | the two scenes of house style §5b, as layout code (Excalifont, fixed seeds, light and dark): `functional` (who does what, the user's path) and `architecture` (folders, CI, external services); generic names for what changes; more scenes in `SCENES` if useful |
| `docs/diagrams/render.py` | nothing: exports each scene to a self-contained SVG. Private repository: commit a 2x PNG of each light export too, and replace each `<picture>` of the README with a plain `<img>` on it (V6 of readme-style: the GitHub iOS app does not load a `<picture>` there) |
| `docs/assets/header.svg`, `social-preview.html` | the mascot (`#mascot`, a pixel character for the project, same in both files), icons if wanted; keep the frame, the palette and the embedded JetBrains Mono |
| `docs/assets/src/render-visuals.sh`, `docs/assets/src/README.md` | nothing (how to render) |
| `.github/labels.local.json` | one `area:` label per module |
| `.github/repo-settings.json` | nothing: description, website and topics, applied by Belayline at merge (completed, never overwritten) |

Look and layout of the README follow `/readme:readme-style` (house style, rule ids, `readme-audit.py`): the template
passes its audit except the source map, finished by hand.

## 4. Render

```sh
CHROME=<chrome or chromium binary> docs/assets/src/render-visuals.sh      # header.png 2560x720, social-preview.png
python3 docs/diagrams/gen.py
EXCALIDRAW_TOOLS=$HOME/.cache/excalidraw-tools CHROME=… python3 docs/diagrams/render.py docs/diagrams \
  functional functional-dark architecture architecture-dark
for n in functional functional-dark architecture architecture-dark; do python3 .harness/scripts/diagrams-render.py --stamp "$n"; done
```

The Excalidraw tools folder is built once with Node.js (`docs/assets/src/README.md`, or the readme plugin's `assets/diagram-tools.sh DIR`). Both diagrams are drawn now, from the first commit, with the real parts: the sources (`gen.py`, `.excalidraw`) and the exports (`.svg`) are committed together. In a cloud session the
container's Chromium works (`/opt/pw-browsers/chromium-*/chrome-linux64/chrome`). **Look at every PNG and SVG**
before committing: text overflow, overlapping boxes, dark variant readable. An arrow must not cross a box.

## 4b. Discoverability (SEO)

GitHub search, Google and link previews read the same few fields. All of them, every time, for a public repository
(a private one is not indexed: description and topics only, for the operator's own search):

| Field | Rule | Where |
|---|---|---|
| Name | the main keyword, kebab-case, no `my-`/`test-` | the repository |
| Description | one sentence, keywords first (search shows ~160 characters), no emoji soup, true when scope changes | `repo-settings.json` |
| Topics | 5 to 15; check use: `gh api -X GET search/repositories -f q='topic:<t>' --jq .total_count`, keep the widely used spelling (`ai-agents`, not `aiagents`) | `repo-settings.json` |
| Website | product, docs or store page; GitHub Pages if the project has a site | `repo-settings.json` `homepage` |
| README | `<h1>` = name, the tagline in the first lines with the keywords, headings in words people search for, alt text on every image | `README.md` |
| Social preview | the banner's twin, 1280×640 (house style §2b): the image of every shared link | uploaded by hand |
| Licence | a `LICENSE` file at the root, so GitHub detects it (licence filter, sidebar) | `LICENSE` |
| Releases | a tag and a release per version once something ships (the sidebar and search show them) | `/release` |

Check an existing repository with `readme-audit.py --seo` (`/readme:readme-style`, rules G1–G4).
Without Belayline (no `harness.yml` to apply the settings), give the operator the commands instead of running them:
`gh api -X PATCH repos/<o>/<r> -f description=… -f homepage=…` and
`gh api -X PUT repos/<o>/<r>/topics --input <(jq -n '{names: […]}')`.

## 4c. Review services (opt-in, the owner's own credential)

Nothing here is on by default: ask which review the repository gets. How-to, credential table and threat model:
[references/ai-review.md](references/ai-review.md).

| Repository | Review |
|---|---|
| public, 10 stars or more | CodeRabbit free (`.coderabbit.yaml` comes with the harness) |
| public under 10 stars (CodeRabbit only on request), or private (CodeRabbit free = summary only) | AI review, alone or with CodeRabbit |

AI review: add `--ai-review <mode>` to the §3 command, plus one `--review-author <login>` per author whose PRs the
owner pays for (default: the owner; add the project's agent account). It writes `.github/workflows/ai-review.yml`,
which reads the secret or variables by name only.

| Mode | Engine | Pays |
|---|---|---|
| **`api`**: the operator's repositories, always | Messages API, called by the workflow | API credit, Anthropic's promotional credit included |
| `claude-code` | Belayline's reusable review (Claude Code), pinned by commit | API credit that covers Claude Code |
| `subscription` | Belayline's reusable review | the owner's Claude subscription |

For the operator, the answer is `api`, without asking: the review consumes the API credit Anthropic grants, never
the subscription. For anyone else, ask which they pay for. If the harness's `harness.yml` has a `review` job, keep it
commented (one review, not two).

The credential is the owner's, set in this repository by the owner (§5). The agent never creates, reads or prints
it, and never copies one from another repository.

## 5. Check and deliver

```sh
pre-commit run --all-files
python3 .harness/scripts/readme-check.py          # 0 gaps
GH_TOKEN=$(gh auth token) python3 .harness/scripts/readme-progress.py --repo <owner>/<name>   # once issues exist
```

Commits `repo: …` / `harness: …` / `docs: …`, then a draft PR with the Belayline body (issue line, `Claim:`,
problem / change / tests, `Docs:`). Operator actions to list in the report, never done by the agent:

- 🟠 upload `docs/assets/social-preview.png` (Settings → General → Social preview);
- 🟠 description, topics, website: applied at merge by Belayline (check the `settings` job), by hand otherwise (§4b);
  labels sync if the harness workflow does not do it;
- 🟠 review services chosen in §4c: install CodeRabbit; for the AI review, its credential in this repository (`api`:
  the two WIF variables, or `ANTHROPIC_API_KEY`; `subscription`: `claude setup-token` then
  `gh secret set CLAUDE_CODE_OAUTH_TOKEN`; the Claude GitHub App for `claude-code` and `subscription`), steps in
  [references/ai-review.md](references/ai-review.md);
- 🟠 branch protection / ruleset of the integration branch; merge of the PR.
