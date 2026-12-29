---
name: appstore-release
description: Publish a version of one of the operator's iOS apps on the App Store — pre-submission checks, promotion of the TestFlight branch to the App Store branch (Xcode Cloud builds it), version and build attached, Nouveautés, submission for App Review with the operator's typed confirmation, release type, then tag, GitHub release and archive. Use for "publier sur l'App Store", "soumettre à Apple", "release 1.2", "mise en ligne", "/appstore-release".
---

# /appstore-release

Part of the publication chain (`app-publish`). The submission is always the operator's decision.

## Before the promotion

1. `asc-preflight.py <app>`: no red line except the build, which comes with the promotion; the operator confirms its
   list of what the API cannot show.
2. The visuals checklist (`appstore-visuals`, reference section 9) and the listing checks (`appstore-listing`).
3. `/app-publish:appstore-compliance` done on **this** build: review notes that match it, App Privacy published, the
   first in-app purchase of each type and the header and search images in the same submission.
4. The build to ship has been on TestFlight and the operator has tried it.
5. Version: `MARKETING_VERSION` bumped as the app repository does it; Nouveautés drafted from the changes since the
   last live version (user-visible, in the app's language, 4000 max), shown to the operator.
   Several languages: `--whats-new` fills the primary locale only; the others come from their `fiche.<locale>.json`
   (`fastlane metadata`), sent once the version exists. The command stops before waiting for the build if one is empty:
   when it has just created the version, send the fiches, then run it again.

## Release

1. **Promotion PR** `<testflight>` → `<app_store>` with a merge commit, only when the operator asks; the operator
   merges it. Xcode Cloud (`app_store_workflow` of the app config) archives and uploads.
2. **Dry run** (free): checks the key, the app, the version and finds the Xcode Cloud build.
   ```sh
   P="${CLAUDE_PLUGIN_ROOT}/tools"
   python3 "$P/asc/asc-release.py" <app> --commit <merge sha> --version X.Y.Z --whats-new notes.txt
   ```
   Then look inside **that** build, which is another binary than the TestFlight one: the operator downloads its archive
   (App Store Connect › Xcode Cloud › the build › Artifacts) and
   `python3 "$P/asc/build-check.py" <app> <App.xcarchive> --channel app_store --version X.Y.Z --build N` has no red line,
   and no yellow one about a check missing from the app config.
3. **Submit** after the operator's explicit OK: same command with `--submit`. It asks the operator to type
   `submit <bundle id> <version>` on the terminal; an agent cannot answer it, so the operator runs that command
   (or a CI workflow triggered by the promotion passes `--yes`, the merge being the decision). Default release type
   `MANUAL`: the operator clicks « Publier » after approval; `--release-type AFTER_APPROVAL` only on request.
4. **Follow**: App Review state in App Store Connect; a rejection is read there (the API does not expose Apple's
   messages) and fixed on the integration branch. A rejection or a failed Xcode Cloud run counts as an attempt
   for this version: say which attempt it is when asking for the next promotion; after three, report to the
   operator rather than propose a 4th fix (`/app-publish` § Retry bound).

## After approval and release

- Tag `vX.Y.Z` on the App Store branch and a GitHub release, as the app repository does it, after the operator's OK
  (a tag push is outward-facing).
- Archive the published visuals (`appstore-visuals`, reference section 8).
- Close the release issue with the links.
