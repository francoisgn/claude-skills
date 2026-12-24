# The iOS Simulator pane of Claude Code Desktop

Source: [Test iOS apps in the simulator](https://code.claude.com/docs/en/desktop-ios-simulator), French version read
2026-12-24. Public beta: **older than three months, or a behaviour that differs on screen: read the page again** and
update this file. Taken from the page, not yet tried on one of the operator's apps: note what a first real use shows in
[`lessons.md`](lessons.md).

Claude builds, installs and launches the app in a simulator, taps, types and reads the screen, while the operator
watches or taps in the same pane. No computer use needed.

## When to use what

| Need | Use |
|---|---|
| Check a fix or a screen, walk a flow (onboarding, report, block, delete the account) | the pane |
| Layout on iPhone Duo closed, half open, open | the pane: Claude folds it |
| Final App Store screenshots and previews | the script of `appstore-visuals/capture.md`: repeatable, demo data, size checked |
| Real device: Keychain, iCloud, push, performance | `app-device-build`; the pane never drives physical hardware |
| Cloud session, or CLI | no pane: it needs a **local** session of the desktop app; the CLI goes through computer use |

## What it needs

| For | Minimum |
|---|---|
| The pane | macOS 15, Claude Desktop 1.24012.0, Xcode 26.x or 27 with the iOS platform |
| iPhone Duo | Claude Desktop 4.29.0, Xcode 27.1 with its iOS 27.1 simulator runtime |
| Apple TV, Apple Vision Pro | Claude Desktop 18.35363.0, the tvOS or visionOS runtime, a simulator already created |

- Several Xcodes: the pane uses the one of `xcode-select -p`. After `sudo xcode-select -s <Xcode.app>` (the operator
  types it), quit and reopen Claude Desktop.
- No simulator listed: `xcodebuild -downloadPlatform iOS`.

## Rules

- **Name the simulator in the request** (« run it on the iPhone 17 Pro simulator »). Unnamed, Claude takes any running
  one that no other session uses, possibly one kept for the App Store captures. Parallel sessions: a different one each.
- **No real account, no personal data** on a simulator Claude uses: its screenshots go to Anthropic and are kept like
  the conversation. Demo mode or a dedicated account; the operator types its password.
- Access is asked once per device and then covers taps, typing and screenshots. Building, launching the app and opening
  a URL still follow the session's permission mode.
- Do not tap while the badge « Claude is using this device » shows: the check would reflect the tap, not the app.
- Say what to check, not only « run it »: screen, state, expected result, light and dark, device.
- A simulator Claude started is shut down when unused (about 60 minutes, 10 after a detach) or when the app quits. One
  started from Xcode or Simulator stays up: start it there for a long capture run.

## When it does not work

| Seen | Cause |
|---|---|
| The pane does not open | the goal was not explicit, Claude Desktop is too old, or a third-party provider is in use |
| Build, launch and URL refused | Bash sandbox in strict mode (`allowUnsandboxedCommands: false`). Run the app from Xcode, Claude then taps and captures; turning strict mode off is the operator's call, it applies to every project |
| « turned off by your organization » | a managed setting: `disableMobileSimulatorTools`, `allowedWorkspaceFolders`, or a required sandbox without `allowMobileSimulatorToolsOutsideSandbox` |
