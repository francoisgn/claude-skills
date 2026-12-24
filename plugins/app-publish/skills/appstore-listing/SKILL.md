---
name: appstore-listing
description: Texts of an iOS app's App Store listing — name, subtitle, promotional text, description, keywords, Nouveautés, support / marketing / privacy URLs — drafted, checked against Apple's limits and sent with fastlane deliver (texts only, never a submission). Use when a listing field is empty or to be rewritten, for "description App Store", "mots-clés", "sous-titre", "texte promotionnel", "URL d'assistance", "politique de confidentialité", "/appstore-listing".
---

# /appstore-listing

Part of the publication chain (`app-publish`). Tools: `tools/asc/fiche-check.py`, fastlane lane `metadata`.

## Source of truth: `fiche.json` in the app repository

Crédit Immo's format (`docs/app-store/fiche.json` in its repository), one locale per file, keys = App Store
Connect API attributes:

```json
{
  "version": "1.0", "locale": "fr-FR",
  "appInfoLocalization": {"name": "", "subtitle": "", "privacyPolicyUrl": ""},
  "appStoreVersionLocalization": {"description": "", "keywords": "", "promotionalText": "",
                                  "whatsNew": "", "supportUrl": "", "marketingUrl": ""}
}
```

A listing in several languages has one such file per locale, `fiche.<locale>.json` (`/app-publish` § Several languages);
every command below then takes the quoted pattern or the folder, and `--locale es-ES` / `locale:es-ES` for one language.

Its path is `fiche` in the app config. If the repository has none yet, the draft lives in the task's
`~/agent-work/` folder until the operator decides where it goes (adding it to a repo follows that repo's rules).

## Steps

1. **State**: `asc-state.py <app>` lists the empty fields (required ones in red).
2. **Draft** from the repository, never from memory: product decisions (ADRs), features actually shipped
   (changelog, feature list), privacy facts (`PrivacyInfo.xcprivacy`, no analytics SDK in the code). Do not claim a
   feature the build does not have. Write in the app's language, for its audience.
3. **Limits**: `fiche-check.py <fiche.json>` (name and subtitle 30, keywords 100 **bytes** (an accent counts twice) with no space after commas,
   each longer than two characters,
   promotional text 170, description and Nouveautés 4000, https URLs). Keywords: no repeat of words of the name,
   no competitor's trademark, no "app" / "iPhone".
   No sentence calls the app a beta (2.2), even when « β » is in its name.
   A Chinese character weighs three bytes: about 25 two-character keywords. Apple's "greater than two characters" does not
   say how it applies to Chinese, where most words have two: the tool does not warn on them, App Store Connect decides.
   **Several languages**: `fiche-check.py '<…>/fiche.<locale>.json' --app <app>` also refuses versions that differ, a field
   filled in one language and empty in another, a text identical in two languages, and a site URL of another language.
   A text identical on purpose (keywords made of brand names) is declared in each translation concerned: `"same_text_ok": ["keywords"]`.
   Each text is written for its language, not translated word for word; keywords above all.
4. **Operator review** of the full text, shown in the conversation in one block ready to copy. Points of fact the agent cannot verify (an
   affiliation, a legal mention) are asked, not written.
5. **What is online**: `fiche-diff.py <app> --fiche <f> --base <last fiche sent, from git>`. Exit 3 = the operator
   edited a text in App Store Connect: take it into the fiche or ask, never erase it silently.
   Several languages: `--base` takes the folder of the last files sent (`git archive <rev> docs/app-store | tar -x -C <work>`);
   the guard is per locale, and a live text whose locale is missing from `--base` counts as edited.
6. **Send** after the operator's OK:
   ```sh
   P="${CLAUDE_PLUGIN_ROOT}/tools"
   (cd "$P" && fastlane metadata app:<app> fiche:<fiche.json>)                          # check, nothing sent
   (cd "$P" && fastlane metadata app:<app> fiche:<fiche.json> apply:true [partial:true] [base:<last sent>]) # send
   ```
   `partial:true` sends a listing whose URLs are not online yet; empty fields are left untouched.
   Nouveautés is skipped on a first version (Apple refuses it).
   A language absent from App Store Connect is created by `apply:true` only; with several languages the lane then reads the
   listing back and fails if a text did not arrive. Known limit of deliver: when no existing language changes its name,
   subtitle or privacy URL, a new language may get no App Information; the operator adds it there, then send again.
7. **Verify**: `asc-state.py <app>` again, commit the fiche that was sent; then the operator reads the page in App Store Connect.

## URLs

Support and privacy policy URLs are required to submit, marketing is optional. The operator's apps have their pages
on francois-g.com (`https://www.francois-g.com/<slug>/`, `…/<slug>/assistance/`, `…/<slug>/confidentialite/`, the exact form that answers 200; repository `francoisgn/francois-g.com`,
Crédit Immo's issue #11 and HFR β's #40 are the pattern; the support relay is #19). They are built with
`/app-site-pages`. Never type them: `python3 "${CLAUDE_PLUGIN_ROOT}/tools/asc/site-pages.py" <app> --fiche <fiche.json> --fill`
derives them from the app config's `site.slug` and fills the empty fields with those that answer 200 (a URL goes into
`fiche.json` only once it is online); a field that points elsewhere is kept and reported (`--force` replaces it). Without
`site.languages` the pages are in French; a fiche in a language the site does not have is filled only with `--force`.

## Elsewhere

Age rating, category, content rights, copyright, App Privacy, App Review notes: `/app-publish:appstore-compliance`.
