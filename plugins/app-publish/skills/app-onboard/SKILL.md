---
name: app-onboard
description: 'Plugs an iOS app repository into the App Store publication chain, from nothing to ready for a first TestFlight build — audit of the repository, the operator''s questions asked once, app config, App Store Connect app record, promotion branches (integration, TestFlight, App Store), Xcode Cloud workflows, listing and compliance files. Use for "branche ce repo sur app-publish", "prépare cette app pour l''App Store", "nouvelle app à publier", "crée la fiche App Store Connect", "mets en place les branches et Xcode Cloud", "que manque-t-il à ce repo pour publier", "/app-onboard". An app already plugged in starts at app-publish.'
argument-hint: "<path or owner/name of the app repository>"
---

# /app-onboard: plug an app repository in

App: $ARGUMENTS. Entry of the chain (`/app-publish:app-publish`) for an app that has no config yet. The app
repository's own rules (AGENTS.md, CLAUDE.md, delivery doc) win over this skill: read them before proposing a change.

```sh
P="${CLAUDE_PLUGIN_ROOT}/tools"
```

## 1. Audit (free, read-only)

```sh
python3 "$P/asc/repo-audit.py" <repo>                  # project, schemes, version, encryption, privacy, CI, branches
python3 "$P/asc/repo-audit.py" <repo> --draft-config   # app config draft, unknown values are null
```

Fetch first and audit an **up-to-date** checkout of the integration branch (a detached worktree when the clone is behind
or in use): a stale clone reports gaps already closed. It reads the tracked files statically: open the file behind each 🟠 / 🔴 line before calling it a gap. Then read what it
cannot: README, decision records, changelog, open issues about a release. Show the operator one table: what is ready,
what is missing, what blocks a first build.

## 2. Questions, once

[`references/questions.md`](references/questions.md) lists them, with a recommended answer and where each answer goes.
Answer from the repository first; ask only what is left, in one message, numbered, recommendation first, so that
« 1A 2B 3A » is a full reply. Write each answer where the table says the same day. Never ask one of them twice.

## 3. App config

An app can be half plugged in: look for its record (`GET /v1/apps`), its workflows and a release issue before creating
anything, and tell the session already working on that repository.

`<apps folder>/<key>.json` from the draft (`${CLAUDE_PLUGIN_ROOT}/examples/app.example.json` shows every field). Only
values read in the repository, given by the operator or read in App Store Connect; an unknown value stays `null`.

## 4. App record in App Store Connect (by the operator)

Apple's API cannot create it, and no build can be uploaded before it exists. Prepare the values, the operator clicks
Apps › **+** › New App:

| Field | Rule |
|---|---|
| Platforms | iOS; more platforms = one purchase, same bundle id |
| Name | 2 to 30 characters, unique per language on the store; have a second choice ready |
| Primary language | the language of the listing |
| Bundle ID | the exact one of the project; **locked after the first build** |
| SKU | internal, never shown, **locked at once**: letters, digits, `-._`, no leading `-._` |
| User access | full or limited |

The Account Holder must have signed the latest agreement (Business). An individual's developer name is their legal
name. Then put the record's Apple ID in `asc_app_id` and run `asc-state.py <key>`: it must answer.

## 5. Branches

Model: `<integration>` → `<testflight>` → `<app store>`, promotions by PR with a **merge commit**. Default names
`develop`, `beta`, `main`; keep the repository's own names when it has some.

- Create a missing branch **from the integration branch**, never as an orphan: with no common history the first
  promotion needs an unrelated-histories merge by hand (HFR β).
- Protection: PR and green checks, no force push, no deletion; merge commits allowed on the two promotion branches.
- Creating or protecting branches changes the shared repository: show the commands, then wait for the operator's OK.

## 6. Xcode Cloud

[`references/xcode-cloud.md`](references/xcode-cloud.md): prerequisites, the two workflows, secrets, build numbers, first
run. The first workflow is made in Xcode by the operator. Put the exact workflow names in the config.

## 7. Files of the repository

Through the repository's own process (issue, branch, review), usually `docs/app-store/`:

| File | Skill |
|---|---|
| `fiche.json`, or one `fiche.<locale>.json` per language | `/app-publish:appstore-listing` |
| `compliance.json`, `review-notes.txt` | `/app-publish:appstore-compliance` |

Gaps in the app itself (privacy manifest, policy link, purpose strings, encryption key) become issues there.

## 8. Done when

1. `repo-audit.py` has no 🔴 left without an issue or an explanation.
2. `asc-state.py <key>` answers.
3. The config has no `null` except a value the operator postponed.
4. The operator has the next step: visuals and texts in parallel, then `/app-publish:testflight`.

Finish with `asc-preflight.py <key>`: its red lines are the plan up to the submission.
