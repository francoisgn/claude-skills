# Questions to the operator when an app is plugged in

Look for the answer in the repository first. Ask the rest in one message, recommendation first. "Goes to" is where the
answer is written, so that no later session asks again.

## Identity

| # | Question | Recommendation | Goes to |
|---|---|---|---|
| 1 | Name on the store, and a second choice? | the name on the Home Screen; no other brand's name (4.1, 5.2.1) | `name` of the config, `fiche.json` |
| 2 | Bundle id: definitive? | the project's; final after the first build | `bundle_id` |
| 3 | First version number? | the project's `MARKETING_VERSION`; a new app starts at 1.0.0 | the project, a decision record |
| 4 | Which icon is the primary one? | the one of the store visuals | the project |
| 5 | iPhone only, or iPad too? | what is really designed: iPad means iPad screenshots and iPad review | `devices` |
| 6 | Languages of the listing? | the app's languages, one `fiche.<locale>.json` each | `primary_locale`, `fiche`, `site.languages` |

« β » or « beta » in the name or texts: guideline 2.2 keeps betas off the App Store. If it is part of the name, no
sentence of the listing calls the app a beta, and the review notes say so.

## Distribution

| # | Question | Recommendation | Goes to |
|---|---|---|---|
| 7 | Names of the three branches? | the repository's, else `develop`, `beta`, `main` | `branches` |
| 8 | Who opens and who merges a promotion? | the agent opens on request, the operator merges | the repository's rules |
| 9 | Release by hand or automatic after approval? | by hand (`MANUAL`) | `compliance.json` |
| 10 | Price, countries? | free, every country; ask when the content is regulated | App Store Connect |
| 11 | EU trader status (DSA)? | the operator's own legal assessment, never the agent's | App Store Connect, Business |
| 12 | Internal testers? External ones? | internal first; external needs Apple's beta review | App Store Connect |

A first beta build often shows version `X` while the listing says `Y`: settle question 3 before the first promotion.

## Review and compliance

| # | Question | Recommendation | Goes to |
|---|---|---|---|
| 13 | Does the app have a login? A demo account for Apple? | yes, a dedicated account: Apple asks for one for account-based features | App Store Connect only, never a file |
| 14 | What leaves the device, to whom? | answer from the code, then have it confirmed | policy page, manifest, App Privacy |
| 15 | Third-party content or brands? Written permission? | keep the proof at hand, Apple may ask | `compliance.json`, review notes |
| 16 | Members' content? Report, block, moderation? | all of it reachable, signed out too if reading is open (1.2) | the app, review notes |
| 17 | How often do sensitive themes appear? | the honest answer, not the lowest rating | `compliance.json` |
| 18 | Copyright holder, review contact? | the operator types both | `compliance.json` (copyright), App Store Connect |

## Listing and visuals

| # | Question | Recommendation | Goes to |
|---|---|---|---|
| 19 | Public pages: slug, support channel? | `/<slug>/`, support by issue form | `site.slug` |
| 20 | Art direction, order of the images? | two or three rendered directions to choose from | storyboard |
| 21 | Something the operator wants to see in the images? | ask before the captures: a late scene costs a full pass | storyboard |
| 22 | Are the published images versioned in the repository? | the repository's rule on binaries | the repository |
