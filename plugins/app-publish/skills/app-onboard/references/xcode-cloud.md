# Xcode Cloud for the promotion chain

Sources, read 2026-12-23: Apple's documentation, « Configuring your first Xcode Cloud workflow », « Writing custom build
scripts », « Setting the next build number for Xcode Cloud builds », and App Store Connect Help. HFR β is the model that
runs: first TestFlight build on 2026-12-23.

## Before the first workflow

- The app record exists; the repository is reachable by Xcode Cloud (GitHub app installed by the operator).
- The scheme is **shared** (tracked under `xcshareddata/xcschemes/`), `Package.resolved` is tracked.
- If a `.xcconfig` sets the bundle identifier, set it in the target's Signing & Capabilities first.
- `ITSAppUsesNonExemptEncryption` is in the build, or every build waits for an answer. Apple's own encryption only
  (HTTPS, Keychain, CryptoKit): no document needed. An algorithm not provided by the system, on sale in France: a
  French declaration. The answer is the operator's, and a document takes time: raise it at the audit, not at the first
  build (a password manager that ships Argon2 or Twofish is that case).
- Uploads need Xcode 26 / SDK 26 or later and a target of iOS 13 or later (read 2026-12-23; check
  <https://developer.apple.com/news/upcoming-requirements/>).

## The two workflows

| | TestFlight | App Store |
|---|---|---|
| Start condition | changes on the TestFlight branch, that branch only | changes on the App Store branch only |
| Action | Archive, iOS, the store scheme, « App Store Connect » distribution | same |
| Post-action | TestFlight internal testing, with the group | none: `asc-release.py` attaches the build |
| Name | copied exactly in `xcode_cloud.testflight_workflow` | in `xcode_cloud.app_store_workflow` |

- The first workflow is created in **Xcode** (Integrate › Create Workflow); the next ones also in App Store Connect ›
  Xcode Cloud. « TestFlight Internal Testing Only » makes builds that can never be submitted: choose it only on purpose.
- A Release build that needs keys: secret environment variables of the workflow, written to the git-ignored file by
  `ci_scripts/ci_post_clone.sh`, next to the `.xcodeproj`, executable, with a shebang, printing names and never values.
  It fails when a required key is missing: a build without its keys looks fine and loses features.
- Two channels under one bundle id: the only difference is a build setting copied into Info.plist. Set it in a tracked
  `.xcconfig` **after** the `#include?` of the secrets file, or that file can override it. Write both expected values in
  `build_check.info_plist` of the app config, and the keys that must not be empty in `info_plist_not_empty`.
- To have Xcode Cloud itself refuse a bad archive: `ci_scripts/ci_post_xcodebuild.sh` reads the Info.plist under
  `CI_ARCHIVE_PATH` ([set for archive actions only](https://developer.apple.com/documentation/xcode/environment-variable-reference);
  the script also runs when `xcodebuild` failed) and exits non-zero, which fails the build
  ([custom build scripts](https://developer.apple.com/documentation/xcode/writing-custom-build-scripts); both read
  2026-12-29, not tried here). It sees only the files of `ci_scripts/`. Without it, `build-check.py` on the downloaded archive.
- Build numbers come from Xcode Cloud and start at 1. For iOS, a new version may restart lower.
- Artifacts are kept 30 days: download the archive of a published version.

## First run

1. A first promotion, then `asc-testflight.py <key> --commit <sha of the merge>`: it follows the run, waits for
   `VALID`, and names the groups and their testers.
2. **A group without testers installs nothing.** Internal testers are App Store Connect users; the operator adds them.
   Apple's help says Xcode Cloud builds are added to groups by hand; with the post-action and automatic distribution the
   group received the build (HFR β). Believe what the tool reads, not the setting.
3. On the device, check what the build shows: name, icon, version, and one feature that needs a key.
