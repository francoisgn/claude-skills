---
name: testflight
description: Ship a build of one of the operator's iOS apps to TestFlight by promoting the integration branch to the TestFlight branch (Xcode Cloud archives, signs and uploads), then follow it to VALID, check its tester groups and set « What to Test ». Use for "TestFlight", "nouvelle bêta", "promotion vers beta", "envoie aux testeurs", "/testflight". Never a local upload.
---

# /testflight

Part of the publication chain (`app-publish`). TestFlight is fed only by Xcode Cloud on a branch promotion.

## Steps

1. **Ready to promote?** On the integration branch: CI green on its tip, nothing in flight the operator wants in
   (open PRs, the app repository's own release checklist), version and build numbers as the repository manages
   them. Show the commits the promotion brings: `git log --oneline origin/<testflight>..origin/<integration>`.
2. **Promotion PR** `<integration>` → `<testflight>` (names in the app config `branches`), **only when the operator
   asks**; merged with a **merge commit**, never a squash; the operator merges it (or explicitly tells the agent
   to). The app repository's rules on promotions win.
3. **Follow the build** with the merge commit's SHA:
   ```sh
   P="${CLAUDE_PLUGIN_ROOT}/tools"
   python3 "$P/asc/asc-testflight.py" <app> --commit <merge sha>
   ```
   It waits for the Xcode Cloud run of the config's `testflight_workflow`, then for Apple's processing (`VALID`),
   and lists the groups the build reached (the workflow's TestFlight post-action distributes to the internal group).
   Run it in the background; it can take an hour.
4. **« What to Test »**: draft it from the commits and PRs since the previous TestFlight build (user-visible
   changes, what to try, known issues), in the app's language; after the operator's OK:
   `asc-testflight.py <app> --commit <sha> --what-to-test notes.txt --apply`.
5. **Look inside the build** for the first one of a workflow, and after a change of its secrets, scheme, Xcode version or
   build settings: the operator downloads the archive (App Store Connect › Xcode Cloud › the build › Artifacts), then
   `python3 "$P/asc/build-check.py" <app> <App.xcarchive> --channel testflight --version X.Y.Z --build N`. A red line: no
   tester gets that build; fix on the integration branch. A yellow line about the app config: that check did not run.
6. **Report**: build number, state, groups, link
   `https://appstoreconnect.apple.com/apps/<asc_app_id>/testflight/ios`.

A build is delivered when someone can install it: a group with no tester is a red line, and only the operator adds
testers. Builds expire after 90 days. The TestFlight app does not show the store page: its header and screenshots
are checked in App Store Connect.

## Not done here

- External testers and Apple's beta review: the operator, in App Store Connect.
- Export compliance: set `ITSAppUsesNonExemptEncryption` in the build settings once, or the build waits for an
  answer in App Store Connect.
- A failed Xcode Cloud run: read its log in App Store Connect › Xcode Cloud; fix on the integration branch, then a
  new promotion. When asking for it, say which attempt it is and what failed before; after three failed runs,
  report to the operator rather than propose a 4th fix (`/app-publish` § Retry bound).
