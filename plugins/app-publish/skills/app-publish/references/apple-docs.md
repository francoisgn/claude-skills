# Apple's pages behind these skills

Read 2026-12-23. **Older than three months, or an unknown field or device on screen: read the page again before relying on
a figure**, starting with the first two lines, and update the date and the facts here in the same change.

| Page | What the chain takes from it |
|---|---|
| [Release notes](https://developer.apple.com/help/app-store-connect/release-notes/) | what changed; newest first |
| [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) | minimum Xcode, SDK and iOS; deadlines |
| [Add a new app](https://developer.apple.com/help/app-store-connect/create-an-app-record/add-a-new-app/) | record first, build after; agreement signed |
| [App and compliance information](https://developer.apple.com/help/app-store-connect/reference/app-information/app-and-compliance-information/) | name, subtitle, SKU, rights, DSA |
| [Platform version information](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information/) | limits of the texts, contact, notes |
| [Upload builds](https://developer.apple.com/help/app-store-connect/manage-builds/upload-builds/) | Xcode versions accepted, Xcode Cloud |
| [Screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) | sizes, required devices |
| [Creative assets specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/creative-assets-specifications/) | header, search results |
| [Manage your App Store assets](https://developer.apple.com/help/app-store-connect/manage-app-information/manage-your-app-store-assets/) | Asset Library, statuses in which images are editable |
| [Age ratings](https://developer.apple.com/help/app-store-connect/reference/app-information/age-ratings-values-and-definitions/) | definitions, both scales, regions |
| [Manage app privacy](https://developer.apple.com/help/app-store-connect/manage-app-information/manage-app-privacy/), [details](https://developer.apple.com/app-store/app-privacy-details/) | data types, « collect » |
| [Export compliance](https://developer.apple.com/help/app-store-connect/manage-app-information/overview-of-export-compliance/) | when a document is needed |
| [DSA trader requirements](https://developer.apple.com/help/app-store-connect/manage-compliance-information/manage-european-union-digital-services-act-trader-requirements/) | self-assessment, published contact details |
| [Accessibility labels](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels/) | voluntary for now, criteria per feature |
| [TestFlight](https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview/) | testers, 90 days, beta review |
| [Submit an app](https://developer.apple.com/help/app-store-connect/manage-submissions-to-app-review/submit-an-app/) | draft submission, then submit |
| [Complete review](https://developer.apple.com/help/app-review/before-submitting-for-review/complete-review) | what the notes must say, demo account, documents |
| [App Review Guidelines](https://developer.apple.com/app-store/review/guidelines/) | the rules themselves |

## Facts easy to get wrong

- Keywords: 100 **bytes**, so an accent costs two; each longer than two characters; no app or company name.
- Review notes: 4000 bytes. Review contact phone: international format with `+`.
- Support URL: must lead to a real way to reach the publisher.
- « Nouveautés » does not exist for a first version, and is required for every later one.
- Images are locked while the version is « Ready for Review », « Waiting for Review » or « In Review ».
- The header and search images of a first version go in **the same submission** as the version.
- Screenshots: no alpha channel; one set in the highest size is enough, Apple scales down. iPad 13-inch as soon as the
  app supports iPad. iPhone Duo: required from April 2027 for apps built with the iOS 27.1 SDK or later.
- At most two open submissions per platform: one with a version, one without.
- Up to 24 hours between the release and the store page.
- Once a version is approved, a new build with the same version number is refused, TestFlight included (« train version … is
  closed for new build submissions », reported on [Apple's forums](https://developer.apple.com/forums/thread/39028), not
  in the help pages): bump the version before the next promotion.
- Bundle ID locked after the first build, SKU at creation.
