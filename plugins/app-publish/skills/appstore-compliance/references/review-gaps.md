# What App Review looks for, checked in the code

Sources: App Review Guidelines and App Review Help, read 2026-12-23. « Seen » marks a gap really found while publishing
one of the operator's apps. For each line: evidence as `path:line`, or « not applicable » with the reason.

| Guideline | Check | Seen |
|---|---|---|
| 1.2 members' content | a way to report **every** kind of member content, block an author, filter, reach the publisher; try each signed out | HFR β: one list could not be reported; blocking dead-ended signed out |
| 2.1 complete | no placeholder, no dead link; demo account or demo mode; purchases visible to the reviewer | |
| 2.2 beta | no « bêta », « test », « démo » describing the app in its texts, images or first screens | HFR β: the listing said « version bêta » |
| 2.3.1 honest | features hidden or changed for some users are told in the notes | |
| 2.3.3 screenshots | **more than half** per device show the app in use; same interface as the build | |
| 2.3.7 metadata | keywords longer than two characters, no other app's or company's name | HFR β: two-letter keywords |
| 2.3.10 | no other mobile platform named | |
| 3.1.1 purchases | digital content sold only through in-app purchase | |
| 4 design | signing in or registering does not throw the user into the default browser | |
| 4.1, 5.2 brands | no other's name, icon or brand without written permission; an unofficial client says it is one | |
| 4.8 login services | a third-party login (Google, Facebook…) comes with an equivalent private option; the service's own account does not trigger it | |
| 5.1.1(i) policy | the policy is linked in App Store Connect **and inside the app** | HFR β: no link in the app |
| 5.1.1(ii) purpose strings | each says what the feature does with the data, localized; SDKs included | |
| 5.1.1(v) accounts | creation in the app means deletion in the app; no login wall for what needs none | |
| 5.1.2 sharing | tracking only after the system prompt | |
| Privacy manifest | every required-reason API used, packages included, is declared | HFR β: `systemUptime` in a package |
| iPad | an iPhone-only app also runs on iPad in compatibility mode: try it | |

## If Apple refuses

1. The reason is read by the operator in App Store Connect › App Review; the API does not give the messages.
2. Quote it word for word, find the guideline here, answer with evidence or fix. One fix per point raised.
3. A bug-fix update refused for something else: if the message offers « Bug Fix Submissions », replying (without
   resubmitting) lets this version through and the point is due in the next one.
4. Editing a refused item is possible **once** before resubmitting. An appeal goes to the App Review Board.
5. An expedited review is for a critical bug or a dated event, asked after the submission.
6. Add the case to the « Seen » column. It counts in the retry bound (`/app-publish:app-publish`).
