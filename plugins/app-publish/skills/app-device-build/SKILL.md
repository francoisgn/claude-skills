---
name: app-device-build
description: Build one of the operator's iOS apps for development and install it on the operator's own iPhone or iPad (fastlane build_app + devicectl), optionally carrying over the local data of another build of the app (different bundle id) and forcing build settings for a local check. Use for "installe sur mon iPhone", "build sur le device", "mets la dernière version sur mon Duo", "/app-device-build". Not for TestFlight or the App Store (see testflight, appstore-release).
---

# /app-device-build

Part of the publication chain (`app-publish`). Runs on the operator's Mac only. A check that does not need the physical
device is faster in the simulator pane: [`claude-simulator.md`](../app-publish/references/claude-simulator.md).

## Steps

1. **Source**: the app repository on its integration branch, up to date (`git fetch` then fast-forward). Never
   switch branches in a working tree that a running build reads: use a `git worktree` for other work meanwhile.
2. **Prerequisites**: the git-ignored secrets file the project needs (its README says which); ask the operator if
   it is missing, never create or print it. Read the real identity:
   `xcodebuild -showBuildSettings -project <project> -scheme <scheme> -configuration <conf> | grep -E "PRODUCT_BUNDLE_IDENTIFIER|DEVELOPMENT_TEAM|INFOPLIST_KEY_CFBundleDisplayName|ASSETCATALOG_COMPILER_APPICON_NAME"`.
3. **Build** (output in the task's `~/agent-work/` folder):
   ```sh
   P="${CLAUDE_PLUGIN_ROOT}/tools"
   (cd "$P" && fastlane device_build app:<app> out:<folder> [overrides:"KEY=value;KEY2=value"])
   ```
   `-allowProvisioningUpdates` is passed only when the app config allows it (operator's team only; it registers the
   device and creates a development profile). `overrides` forces build settings for a local check of a change not
   merged yet; say so when reporting, the installed app then matches no commit exactly.
   After three failed builds, stop and report to the operator before a 4th (`/app-publish` § Retry bound).
4. **Check the built app** before installing: unzip the `.ipa`, then
   `python3 "$P/asc/build-check.py" <app> <folder>/<App>.app` (identity, version, SDK, empty keys, privacy manifest,
   signature). No `--channel`: this build is for neither. Read the icon in `Info.plist`
   (`CFBundleIcons.CFBundlePrimaryIcon.CFBundleIconName`).
5. **Device**: `xcrun devicectl list devices` (physical, `available (paired)`); name the device and its model to
   the operator.
6. **Install after the operator's OK**: `xcrun devicectl device install app --device <udid> <folder>/<App>.app`.
   Same bundle id: installs over, data kept.
7. **Report**: commit, version (build), bundle id, name and icon shown, device.

## Carrying data over from another build (different bundle id)

Only when the operator asks. The data container of a development-signed build can be read and written; Keychain
and iCloud cannot be moved.

1. `xcrun devicectl device info apps --device <udid>` to find the source build.
2. Back up the source container into the task folder (`chmod 700`, it may hold personal data; note it in the
   README): `xcrun devicectl device copy from --device <udid> --domain-type appDataContainer --domain-identifier <source bundle> --source / --destination <folder>/backup`.
3. Stage only app data: `Library/Application Support/**`, `Documents/**` if not empty, and
   `Library/Preferences/<source bundle>.plist` renamed to `<target bundle>.plist`. Skip caches, `tmp`, snapshots,
   WebKit data, saved state.
4. Install the target app first, then copy each staged file with
   `xcrun devicectl device copy to --device <udid> --domain-type appDataContainer --domain-identifier <target bundle> --source <file> --destination <relative path>`.
5. Read back with `xcrun devicectl device info files ... --subdirectory "Library"`.
6. Tell the operator: accounts in the Keychain need a new login; iCloud data follows only if the target build has
   the iCloud entitlement (check `codesign -d --entitlements - <App>.app`).
7. Delete the backup once the operator confirms the data is there.
