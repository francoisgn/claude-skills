---
name: archive-cleanup
description: Clean an old work/legacy repo before archiving or publishing it - full-history scan for secrets and identifying data (employer, customers, colleagues, internal hosts, product names), consistent anonymisation, analysis of backup/versioned script copies, obvious fixes, docs, pre-commit + CI, licence, then history purge (orphan commit + GitHub repo recreation). Use when the user wants to "clean", "sanitize", "anonymise", "archive" or "make public" an old repo from a previous job.
---

# Archive cleanup playbook

Goal: an archived repo with no secret, nothing identifying the former employer or
its customers, documented code, and a history that cannot leak the old content.

Ground rules:
- Work on a branch; commit/push only when the user asks.
- Destructive steps (orphan commit, force-push, repo delete, gc) are **run by the
  user** (`! <cmd>`): give the exact command, then verify afterwards.
- Never write the real names you found into the repo (docs included); report
  them in chat only.
- Temp copies of the original content go in the scratchpad and are deleted at the end.

## 1. Snapshot & inventory

```sh
gh repo view --json visibility,url
git log --stat --format='--- %h %ad %ae %s' --date=short   # deleted files, sanitize commits
git ls-remote origin                                        # branches, refs/pull/*
git archive <first-commit> | tar -x -C "$SCRATCH/hist"     # original upload
# incremental history (files added/edited over many commits): extract EVERY blob version
# POSIX sh: runs the same in bash, zsh, dash (no `path` variable: special in zsh)
git rev-list --all --objects | while read -r sha name; do
  [ -n "$name" ] && [ "$(git cat-file -t "$sha")" = blob ] || continue
  git cat-file -p "$sha" > "$SCRATCH/blobs/$(printf %s "$name" | tr / _)@$(printf %.7s "$sha")"
done
```

- "Sanitize" commits on top of an upload leave the originals in history: always
  scan **every commit**, not only HEAD. `git archive <first-commit>` only covers a
  single upload; when files arrive over many commits, use the blob extraction.
- `git show <sanitize-commit> | grep '^-'`: the removed lines are a ready-made
  list of real terms (emails, customer paths, internal hosts) to hunt elsewhere.
- Extracted blobs from `.github/…` start with `.`: scan with `grep -r` / `ls -A`,
  not `$(ls)`, or they are silently skipped.
- Commit messages and author/committer fields are content too
  (`git log --all --format='%an|%ae|%cn|%ce|%B'`).
- List files referenced but missing (manifests → absent sources, deleted scripts).
- A "cleaning" commit that deleted live code = the code only exists in history:
  restore it (anonymised) before any history rewrite, or it is lost. Same for
  content a sanitize commit blanked out (`/path/file.conf` placeholders in usage
  strings): restore the original, **then** anonymise it, so the archive keeps
  its meaning.

## 2. Sensitive-data scan (HEAD **and** extracted history)

| Class | Pattern / idea |
|---|---|
| Credentials | `passw\|pwd=\|secret\|token\|api_?key\|BEGIN .*PRIVATE\|://[^/ ]+:[^/ ]+@` |
| Emails / people | `[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}`, colleagues' names, author fields |
| Network | IPv4 (`([0-9]{1,3}\.){3}[0-9]{1,3}`), internal domains (`.lab.`, `.sys.`, `.corp`, `.its`, `smtp-internal`), hostnames |
| Business | employer, customers, acquirers/partners, partner IDs/prefixes in filename patterns, chain/site codes |
| Indirect | **internal product/platform names** (identify the employer on their own), team names |
| Hiding places | lock files (`Puppetfile.lock`…), `*.old`, commented examples, usage strings, mail templates/logos, **file and folder names**, **variable names** (`odateCUST`, `date_<customer>`), config paths in usage examples (`conf/<platform>/<customer>/…`), header comments (`# <name>`, `# <mail>`) |
| Weak obfuscation | reversed names (`sixa` = `axis`): put back the right way, then obfuscate properly (codename); jokey fake names/domains (`<firstname>-…`, `company.com`) → standard placeholders of step 3 |
| Tone | profanity, jokes, comments disparaging the employer/R&D (`shit\|fuck\|wtf\|rofl\|dirty\|R&D`): **quote them to the user, don't rewrite** — it's their call. Direct names inside them are still anonymised |

**Not sensitive (keep):** vendor/product names of third-party tools (Axway CFT,
Control-M, BPPM, Nagios…), card networks (Visa, MC, Amex, JCB), generic
infra words. Test: does it point to the employer or to one of its customers?
Customers are anonymised even if famous (they may value discretion). A generic
internal hostname that's already gone from HEAD (e.g. an SMTP relay only in
history) isn't worth any work: the purge removes it.

- Unknown business names: list the rare words of the whole history and read them
  (`grep -ohiE '\b[a-z][a-z0-9_-]{3,}\b' -r "$SCRATCH/blobs" | tr A-Z a-z | sort | uniq -c | sort -n | head -400`).
- Half-done anonymisation often also breaks code (renamed in one file, not in others).
- Re-scan after replacing, **including the docs just written**.
- Keep the **full list of real terms** found (chat or scratchpad, never the repo)
  and extend it at each finding: every later grep (re-scan, post-purge check,
  step 8) uses that complete list, not a partial one retyped from memory.

## 3. Anonymise consistently

| Real | Replacement |
|---|---|
| Employer | `contoso` (keep case: `Contoso`, `CONTOSO`) |
| Platform / product name | neutral codename; case-preserving sed; `git mv` files/dirs; `grep -ri <old>` must return nothing |
| Customers / acquirers | `custa`, `custb`, `acq` (files renamed too) |
| People / team emails | `ops-support@contoso.example`, `ops-team@contoso.example`, `noreply@contoso.example` |
| IPs / hosts | `192.0.2.x` (TEST-NET), `smtp.contoso.example`, generic hostnames |
| Author | GitHub handle + `<id>+<handle>@users.noreply.github.com` |
| Key IDs / partner prefixes | placeholders (`12121212`, `NXX`) |

Ticket numbers (OPS-1234…) can stay: harmless, useful for tracing evolution.
Stay shell-agnostic (the local shell may be zsh, bash or sh):
- `sed -i` differs: BSD/macOS `sed -i '' -E`, GNU `sed -i -E`. Portable:
  `perl -pi -e 's/…/…/g'`, or check `sed --version` first. Add `LC_ALL=C` for
  binary-ish files.
- Word splitting differs: bash splits an unquoted `$F` holding a file list, zsh
  does not. Never rely on it: pass file lists through `xargs` (`grep -rl … | xargs perl -pi -e …`)
  or a `while read -r` loop, which behave the same everywhere.
Renamed identifiers that are also template tokens in external config
(`%odate<CUST>%`) must be renamed on both sides; note it in the analysis doc.

## 4. Review & document

- Backup/versioned copies (`backup.<file>_<date>`, `-v2`, `-evol`…): `diff -w` each
  family against the live version → `docs/ARCHIVE-ANALYSIS.md` with:
  architecture, evolution table per family, algorithms worth keeping, bugs
  (🔴/🟠/🟡), what the backups add vs. live code, and a changes section.
- Fix only obvious bugs; mark each with `# <year> AI review (Claude) fix: <why>`.
  Everything else goes to a *Known issues* table (module README).
- Typical findings: templates overriding their own parameters with hardcoded
  values, loops over a literal word (missing `$`), passwords logged in clear,
  `StrictHostKeyChecking=no`, `for x in $(ls …)`, copy-pasted resources,
  `chmod 777`, `eval` on config values,
  stray `&` after `exit`.
- Sourced libs (`. ${dir}/../common/x.sh`) vs. repo tree: flat uploads break the
  expected layout, and deleted/renamed libs leave dangling sources → document the
  deployed layout in the README (or restore the file), don't silently rewrite paths.
- Delete the backup folders once documented.
- README: "archived" status, accurate tree/file names, links to docs.

## 5. Tooling

- `.pre-commit-config.yaml`, pinned revs: pre-commit-hooks (yaml/json/merge-conflict/
  private-key/eof/trailing-whitespace with `--markdown-linebreak-ext=md`),
  shellcheck-py, language-specific linters. Exclude frozen legacy code from ShellCheck,
  or, when the whole repo is legacy, run it with `args: [--severity=error]` +
  a local `bash -n` hook, and mine `shellcheck -S warning` once for the
  bug table (SC2050 constant expression and SC2043 one-shot loop are real bugs).
  Extensionless scripts are only detected as shell through their shebang
  (`identify`); add `check-executables-have-shebangs`.
- `.github/workflows/pre-commit.yml` replaying `pre-commit run --all-files`.
  Drop leftover third-party CI (Codacy…) whose secrets no longer exist.
- Puppet: `puppet-lint` pinned (`puppet-lint:2.5.2`); `puppet-validate` does not
  install on macOS system Ruby 2.6 → leave it out.
- ERB/templated shell: render with dummy values, then `bash -n` + shellcheck.
- Run hooks twice (fixers modify on first run), must be all green.

## 6. Licence

Code written as an employee (France, CPI art. L113-9: software economic rights go
to the employer) → do not grant GPL/MIT: remove LICENCE and metadata licence
field (= all rights reserved). Mention the ownership question if publishing.

## 7. History purge (user runs, then verify)

```sh
# optional backup, delete once checked
git bundle create ~/<repo>-pre-cleanup.bundle --all
git checkout --orphan clean && git commit -m "Archive <repo> (anonymised, reviewed)" \
  && git branch -D master <work-branch> && git branch -m master
# force-push is NOT enough: refs/pull/* keep old commits reachable forever
gh auth refresh -h github.com -s delete_repo
gh repo delete <owner>/<repo> --yes
gh repo create <owner>/<repo> --private --source . --push   # if "Unable to add remote": git push -u origin master
git reflog expire --expire=now --all && git gc --prune=now --aggressive
```

Verify:
- `git ls-remote origin` → only the clean branch, no `refs/pull/*`
- `gh api repos/<owner>/<repo>/commits/<old-sha>` → 422/404
- `git cat-file -t <old-sha>` → "Not a valid object name"
- **final real-term grep on what GitHub serves**, not only the working tree:
  ```sh
  T='<every real term collected in step 2, joined with |>'
  git clone -q --mirror <remote> "$SCRATCH/verify" && cd "$SCRATCH/verify"
  git show-ref                                                  # only the clean branch
  git rev-list --all --objects | awk '{print $1}' \
    | while read s; do git cat-file -p $s; done | grep -ciE "$T"  # → 0
  git log --all --format='%an|%ae|%cn|%ce|%B' | grep -iE "$T"     # → nothing
  ```
  Then delete the mirror clone.
- scratchpad extracts, bundles, other clones deleted
- **third-party services that ingested the old code** keep their own copy: look
  for traces in history (`.github/workflows/*`, `.codacy*`, `sonar-project.properties`,
  `.snyk`, `.travis.yml`, `codecov.yml`, badges in README) and in the repo's
  installed GitHub Apps/webhooks (`gh api repos/<owner>/<repo>/hooks`, before the
  delete). Ask the user to delete the project on each service (Codacy,
  SonarCloud, Snyk, Codecov, external CI logs/artifacts).
- CI green on the new repo

## 8. Before making it public

- Ownership settled (or risk accepted), no internal product names, no real name,
  no licence granted. Final `grep -ri` on every real term collected in step 2.
