# Lessons from real publications

What went wrong or surprised, and the rule it left. Add a line when it happens, with the app and the date; when a tool can
catch it, put the check in the tool and say so here.

| Seen | Rule | Caught by |
|---|---|---|
| HFR β, 2026-12: 7 of 9 iPad images went online with a keyboard focus frame; only a small contact sheet had been looked at | open **every** final image at full size before the upload: focus frames, clipped clock or battery, empty panes, wrong theme | the eye; `appstore-visuals` step 6; cause removed by `sim-keyboard.swift` |
| HFR β: the operator had rewritten a sentence in App Store Connect; the next send would have erased it | compare what is online with the last fiche sent, before every send | `fiche-diff.py --base` |
| 2026-12, found in review before any upload: an archive built without its git-ignored secrets file compiles, signs and loses features | the build phase fails a release build on an empty key; its opt-out is written on the CI's compile commands only, never exported in a shell | `build-check.py` (`info_plist_not_empty`) |
| 2026-12, found in review: two channels share a bundle id, and the untracked secrets file, included last, could override the channel name | expect a value per channel in the built Info.plist; keep every setting that is not a secret out of that file | `build-check.py` (`info_plist`) |
| HFR β: listing at 5.0, build at 1.0.0, decided in two sessions the same day | one place decides the version (the project); look for a recent version PR before touching the listing | `asc-preflight.py` |
| HFR β: 9+ came from answers entered too low, and « expected » ratings were quoted without reading the real one | read the saved answers first; a rating is a calculation | `asc-compliance.py` |
| HFR β: the listing called the app a beta | no beta wording outside the name | `fiche-check.py`, `asc-preflight.py` |
| HFR β: menu labels in the review notes were guessed from the code's names | quote the strings the user sees | review |
| HFR β: an animated scene took 90 minutes, because hits were thrown away by a strict filter | keep every hit, cap the hunt (20 minutes), report at the cap | the skill's rule |
| HFR β: `beta` was created as an orphan branch | create promotion branches from the integration branch | `app-onboard` § 5 |
| HFR β: a processed build, and a group with nobody in it | a build is delivered when a tester can install it | `asc-testflight.py` |
| HFR β: a release type left on automatic | set `MANUAL` explicitly | `asc-preflight.py` |
| Kadbix, 2026-12: the audit ran on a clone 9 commits late and reported a privacy manifest already merged | fetch, then audit the integration branch as it is on the server | `repo-audit.py` |

## Working with the operator

- Answer « where is it? » with the page's link and what is **not** done yet, before what is.
- A long step says when it will be checked next; past twice the expected time, look at it and say what blocks.
- A decision that a new fact contradicts is asked again with that fact, not applied silently.
- Decisions go in the repository or the app config the same day: the next session reads files, not conversations.
