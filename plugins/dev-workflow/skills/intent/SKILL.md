---
name: intent
description: Turns a request (message, note, idea) into an issue an agent can work from (user story, error behaviours, definition of done, testable acceptance criteria, labels). Use before any work that does not yet have a clear issue. Not for a batch of test feedback (that is feedback-triage).
argument-hint: "[request in one sentence]"
---

# Define the intent

Request: $ARGUMENTS (empty: the request in the conversation).

**Belayline harness.** When `.harness/docs/METHODOLOGY.md` exists, read its §2 (step 1), §2 bis and §4 first: they
complete the steps below, and win if they differ. Without `.harness/`, this page is enough.

1. **Duplicates** first: issues and PRs, open and closed. One exists → complete it rather than create another
   (several → keep the oldest).
2. Write, in the project's language:
   - `### Summary`: "As <who>, I want <X> to do <Y>, so that <benefit>";
   - `### Error behaviours`: each invalid input, external failure, limit, with the expected result (message, code,
     state kept); "none" must be justified;
   - `### Acceptance criteria`: Given / When / Then, each verifiable by a test; if a user sees or does something
     new, at least one starts from the product's real entry point (release build, no debug flag or fixture) and names
     the path, else "Not applicable (<reason>)" (no user interface);
   - `### Test plan (TDD)`: the tests written before the code, one per acceptance criterion, at that criterion's
     own level (an engine test never stands for a user-path criterion; no UI test target → a named check in the
     definition of done): level, fixture or simulator, why each is red today; "Not applicable (<reason>)" only for
     docs or settings;
   - `### Definition of done`: tests (written first, seen red), docs updated, "reachable from the product's real
     entry point" for a user-facing change, review by another model, compliance if the scope requires it, what will
     be validated on the device;
   - `### Success in production`: the signal that shows the change works for users (metric, log, error rate,
     behaviour) and the expected noise that is not alarming; "Not applicable (<reason>)" for a library, docs or
     internal tooling;
   - `### Out of scope` and `### Sources` (nothing guessed).

   A screen (command, endpoint) and the entry point that exposes it ship together: the same issue, or the same lot
   or batch, never a "wire it later" one.
3. **Labels**: type, priority, status, and difficulty if the project has that axis.
   - With the harness: names from `.harness/labels.json` and `.github/labels.local.json`, prefixes from
     `.harness/config.json` → `labels`.
   - Without it: only labels the repository already has, all of them read, not the first page
     (`gh api --paginate "repos/{owner}/{repo}/labels?per_page=100"`, or the GitHub tools; `gh label list` stops at
     30 and is refused in Claude cloud sessions); an axis it does not have is left out.

   A product decision is missing → `status: needs-decision` if that label exists, and in every case the exact
   question at the top of the issue.
4. **Show the text and the labels to the operator before creating the issue**; after approval, create it and give the
   link.
