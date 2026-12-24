# Capturing the real screens

The screenshots show the real app. Method proven on Crédit Immo
(`francoisgn/ios-app_credit-immo`: `scripts/appstore-captures.sh`, `CreditImmo/App/AppStoreCapture.swift`,
`design/appstore/README.md`); port it, do not reinvent it. Mac only.

## In the app: a capture mode, Debug only

- A launch argument names the screen: `-captureAppStore <screen>`. The app then loads a demo data set in memory
  (nothing written, nothing synced), sets the appearance, opens the tab and scrolls to the anchor of that screen,
  and shows no prompt or onboarding.
- The whole mode is compiled under `#if DEBUG`: it cannot ship.
- Demo data: fictional, credible, with no third party's name and no URL in view (guidelines 2.3.9 and 5.2.1,
  Apple's asset best practices); every number comes from the app's own engine.

## On the Mac: one script, one PNG per screen and per device

```sh
xcodebuild -project <App.xcodeproj> -scheme <Scheme> -configuration Debug \
  -destination 'generic/platform=iOS Simulator' -derivedDataPath build/appstore/dd build
xcrun simctl install <udid> build/appstore/dd/Build/Products/Debug-iphonesimulator/<App>.app
xcrun simctl launch --terminate-running-process <udid> <bundle id> -captureAppStore <screen>
xcrun simctl io <udid> screenshot build/appstore/captures/<device>/<screen>.png
sips -g pixelWidth -g pixelHeight build/appstore/captures/<device>/<screen>.png
```

Simulators to create once, named for the purpose, one per size of `gfx/sizes.json`: iPhone with the large
Dynamic Island display (1320 × 2868), iPad 13" (2064 × 2752), iPhone Duo.

What the Crédit Immo script adds, and why:

| Step | Reason |
|---|---|
| A warm-up launch per device, thrown away | The first launch after an install can stay black for more than five seconds |
| Capture once a second until two captures in a row are identical and not blank, with a time limit | Fades, programmed scrolls and animations must be over; a PNG under about 250 KB is a black screen |
| A rejected capture is kept as `.rejected`, never as the PNG | A bad capture must not be taken for a real one |
| Size check of every PNG, failure otherwise | A wrong simulator or orientation is caught before the layout |
| iPhone Duo: unfold and rotate first, then run | `simctl` cannot fold it: use the position and rotation buttons of the simulator pane, or ask Claude to unfold it ([`claude-simulator.md`](../app-publish/references/claude-simulator.md)), else by hand; the script checks the inner display size |

- iPad: disconnect the simulator's hardware keyboard before capturing (`swift scripts/sim-keyboard.swift <udid> off`), or
  iPadOS frames the selected row with its keyboard focus ring.
- iPad: a frame with phone-sized rounded corners cuts the clock and the battery; keep the corner radius small (under 2 %
  of the shown width).
- iPad: open an item so that no column is empty; the status bar shows the real date, `status_bar` cannot change it.
- `simctl` captures carry an alpha channel: only the PNGs written by `gfx/render.js` are opaque and go to Apple.
- Take every screen at the default text size, in the appearance the storyboard names. A capture at an
  accessibility size does not fit a device frame.
- Captures are not committed: `build/` only, archived with the published set.

## App previews (video)

Same demo mode, a scripted visit (tabs, scrolls at the speed of a gesture, reading pauses),
`xcrun simctl io <udid> recordVideo --codec=h264`, then `ffmpeg` to Apple's sizes (`gfx/sizes.json`: `previews`).
Real time only: no speed-up, no frame interpolation, no device frame (guideline 2.3.4). Crédit Immo:
`scripts/appstore-apercus.sh`, `scripts/appstore-apercus-controle.py`.
