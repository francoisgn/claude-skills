---
name: appstore-compliance
description: 'Everything App Review and the law ask of an iOS app beyond its texts and images — App Privacy answers and privacy manifest, age rating, content rights, copyright, categories, export compliance, EU trader status, accessibility labels, App Review notes and demo account, and an audit of the code against the guidelines that most often cause a rejection. Use for "questionnaire de confidentialité", "classification d''âge", "notes pour la revue Apple", "infos à donner à Apple", "faut-il un compte de démo", "catégorie", "droits sur le contenu", "est-ce qu''Apple va refuser", "rejet App Review", "/appstore-compliance". The listing texts are appstore-listing, the images appstore-visuals.'
---

# /appstore-compliance

Part of the publication chain (`app-publish`). Run it **before** the build to submit is made: half of what it finds is
fixed in the app, so in a new build.

```sh
P="${CLAUDE_PLUGIN_ROOT}/tools"
python3 "$P/asc/asc-compliance.py" <app>                          # what App Store Connect holds
python3 "$P/asc/asc-compliance.py" <app> --file compliance.json   # compared with the file, nothing written
python3 "$P/asc/asc-compliance.py" <app> --file compliance.json --apply [--overwrite <field>]   # operator's OK first
```

`compliance.json` (model: `${CLAUDE_PLUGIN_ROOT}/examples/compliance.example.json`) is versioned in the app repository
next to `fiche.json`. It never holds a contact, a phone number or a demo account: the operator types those in App Store
Connect. A field already filled with something else is **not** replaced: it may be the operator's own typing. Show both
values, ask, then `--overwrite <field>`.

## 1. Facts from the code

Read the build that will ship, at a pinned commit; cite `path:line`. The code decides, not the design docs, and not a
label seen in a variable name: quote the interface's strings.

- What leaves the device: hosts, what is sent, when, signed out too. Same audit as `/app-publish:app-site-pages` § 1;
  do it once and reuse it.
- What a signed-out user can and cannot do. Members' content: how to report, how to block, who moderates.
- The gaps App Review looks for: [`references/review-gaps.md`](references/review-gaps.md), line by line. A line
  that needs trying (report and block signed out, account deletion, iPad) can be walked in the simulator pane:
  [`claude-simulator.md`](../app-publish/references/claude-simulator.md).

A gap in the app is an issue in its repository, with the guideline and the evidence, before the submission.

## 2. Privacy: three places, one truth

| Place | Written by |
|---|---|
| `PrivacyInfo.xcprivacy` (collected data, required-reason APIs) | the app repository |
| The privacy policy page, and a link to it **inside the app** (5.1.1(i)) | `/app-publish:app-site-pages`, the app |
| App Privacy answers in App Store Connect | the operator: no API; must be **published** |

« Collect » means sent off the device and kept longer than needed to answer the request, by you **or by a partner whose
code or service you use**. A search box that queries a third party's API with the app's key belongs in that question.
List each data type with its purpose, linked or not, tracking or not, and make the three places say the same.

## 3. Age rating

Set through the API (`ageRating` of the file). It is a calculation from the answers, not Apple's opinion of the app.

- The capabilities come from the code: web access, members' content, messaging, social media, location, dating, ads.
- How often a theme appears cannot be read in the code: propose, the operator decides.
- Never tune answers to reach a rating: Apple can correct it or refuse the app.
- The API returns the scale used **before iOS 26** (4+, 9+, 12+, 17+, and 18+ in France for a 17+). The current one
  (4+, 9+, 13+, 16+, 18+) shows on the App Information page. Say which one you quote.
- « Shared location » and « Dating and relationships » must be answered, by 12 January 2027 for every app.

## 4. The other fields

| Field | Rule |
|---|---|
| Category | what the app does first; Health & Fitness or Medical adds a medical-device declaration |
| Content rights | third-party content shown: declared, with the right to show it (5.2.2) |
| Copyright | `2026 Holder`, no © (Apple adds it) |
| Release type | `MANUAL`: an approval then publishes nothing by itself |
| Export compliance | the key in the build (`app-onboard`, Xcode Cloud page) |
| EU Digital Services Act | the operator's legal self-assessment; without a status the app leaves the EU stores |
| Accessibility labels | voluntary for now; answer only what was tested with the feature on; published once a version is live |
| Price, countries | must be set, even free and everywhere |

## 5. App Review notes

English, 4000 **bytes** at most, in `review-notes.txt`. In this order: what the app is and for whom; what to open
first; what works without an account; the demo account sentence; members' content (report, block, moderation) with the
exact labels; external services used; devices and iOS versions the build was tested on; regional differences, or none;
what surprises (a « β » in the name, an unofficial client, a theme that changes with the date).

**Demo account.** Apple's help asks for working credentials for account-based features and says incomplete submissions
are rejected. Recommend a dedicated account; if the operator declines, write their decision down once and make the notes
say what can be reviewed without it.

Write only what the submitted build does. Update the notes when a fix changes it.

## 6. Done when

`asc-preflight.py <app>` has no red line, and the operator has confirmed its list of what the API cannot show.
