---
name: local-check
description: Writes or updates `scripts/local-check.sh`, the one local command that runs what CI runs (quick and full modes; result OK / FAILED / INCOMPLETE). Use when a project has no local check or only the skeleton, when its CI workflows changed, or when local check and CI disagree.
argument-hint: "[workflow file, default: every workflow that runs on pull requests]"
---

# Write the local check

Workflows: $ARGUMENTS (default: every workflow of `.github/workflows/` triggered by `pull_request` or `push`).

**Belayline harness.** When `.harness/docs/CI-BASELINE.md` exists, read its §3 first: it completes the steps below,
and wins if they differ. Without `.harness/`, this page and [assets/local-check.sh](assets/local-check.sh) are enough.

1. **Start from the skeleton**: the project's `scripts/local-check.sh` if it has the `# >>> steps` marker (the harness
   seeds it); if there is no such file, copy `assets/local-check.sh` from this skill's folder there and keep it
   executable. Its engine (options, summary, exit codes 0 OK / 1 FAILED / 2 INCOMPLETE) stays as is: only the region
   between `# >>> steps` and `# <<< steps` belongs to the project. A project that already has an equivalent command
   (`make check`, `cargo xtask ci`, a `scripts/local-check.sh` without the marker…) keeps it: check it against points
   3 and 4 and name it in the project's agent instructions (point 6) instead.
2. **Read the CI, not memory**: each job and each `run:` step of the workflows, and the manifests they rely on
   (`Package.swift`, `Cargo.toml`, `package.json`, `pyproject.toml`, `Makefile`, lock files) for the commands and
   versions.
3. **One `step` per CI step**, same name, same command, same order:
   `step "<CI step name>" "<tools>" "<paths>" <<'CMD'` … `CMD`.
   - `<tools>`: every command the step needs; a missing one makes the result **INCOMPLETE**, never green.
     `docker` also needs a running daemon.
   - A step that cannot run on this host (macOS build from Linux): `os:Darwin` in `<tools>`; it is listed as
     skipped with the reason, and the result is INCOMPLETE.
   - `<paths>`: globs of the files the step checks, for `--quick`; `""` for a fast step or one that reads
     everything (tests, secret scan).
   - Event data of CI (`${{ github.event… }}`) becomes a local value computed from git (merge base), never a
     secret. A step that needs a secret, deploys or pushes is left out, with a comment saying why.
   - Zero-tests guard, only when `.harness/scripts/tests-ran.py` exists: a test step (xcodebuild, `swift test`,
     pytest, cargo) runs through it, in the workflow too: `python3 .harness/scripts/tests-ran.py <runner> --
     <command>`, with `python3` added to `<tools>`; a filter matching nothing then fails. Without it, the command
     stays the workflow's.
   - An Xcode build never signs: `CODE_SIGNING_ALLOWED=NO`, never `-allowProvisioningUpdates`.
   - Not added: CI runner emulation (act…), linters the CI does not run.
4. **Make drift visible**: if the project has tests, one that reads the workflow and the script, and compares the
   names and commands of their steps, in order (steps left out on purpose are listed in the test).
5. **Run it**: `scripts/local-check.sh` then `scripts/local-check.sh --quick`; read the summary. A step that fails
   on a clean branch is a CI finding to report (an issue, once the operator agrees), not a step to remove.
6. **Name it** in the project's agent instructions (`CLAUDE.md` › Build and tests, or `AGENTS.md`):
   `scripts/local-check.sh` before every push, `--quick` while working. With the harness, `/lot-finish` step 1 runs
   it.

Propose the diff to the operator. The script is the project's file from then on: nothing rewrites it, the harness sync
included.
