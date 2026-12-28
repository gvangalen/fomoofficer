# Mobile reports organization

Frozen application source: `296a13ba6a0cf2479fe74a4041941192844ce5a3`, draft PR #1791.

## Scope

- Reports opens by default; Trade reviews is a separate tab. A review deep link opens its exact review. Selecting a report clears the stale review route parameter without remounting the review list, so its selection/week/pagination are retained across tab switches.
- Period selection precedes the report date and compact history/PDF/options controls. Generating remains an explicit action under More options; existing generation token polling, single-flight locking, date checks and export service remain in use.
- A single inset summary surface shows existing report summary, available source scores and outlook. Every mapped report section is separately expandable; the previous six-section/one-companion render truncation is removed. No new financial metric or trading recommendation is calculated.
- Personal CFO reflection loads only when its explicit button is pressed. Opening Report, switching periods or selecting a reflection option no longer starts a model conversation automatically. Requests have a single-flight lock and unmount guard.
- Trade reviews use a compact neutral heading. Weekly evidence is expandable and exchange-import controls follow the list, retaining their existing explicit expansion and confirmation flows. Review editing and backend contracts are unchanged.
- New primary control copy is provided in Dutch, English and German. Backend-supplied report prose and pre-existing detailed evidence labels are not machine-translated.

## Build validation

- TypeScript and Expo lint pass: 0 errors / 79 warnings (previous UI baseline: 80 warnings).
- All 111 existing mobile script tests pass, including generation polling/date validation, PDF response handling and review evidence. No new tests mirroring style properties were added.
- Web export passes. The initial QA export inherited the production API setting, so independent QA stopped that browser attempt without accepting it. It was replaced with an explicit local API export (`http://127.0.0.1:18001`), bundle `index-50e9f2c2a48f3453bd09e79a010f8a91.js`, SHA256 `470949021cc3311867b54650a347d4e1664186e30679229b54e5adf8384234ab`. The explicit local base overrides the existing unused production fallback.
- Signed iOS Release build and strict codesign verification pass. Final native JS bundle SHA256: `c487a3b4283d3d82ec7cdfffc64973f0766a1218735d40ed91df02db5b6607ed`.
- devicectl confirms install and process launch of the final build on the unlocked physical iPhone 17 Pro / iOS 27.2.1, preserving the existing session. Mac screen reading works; remote taps failed with `noWindowsAvailable`. Build therefore has no final native report interaction/layout acceptance. The user was asked to open Reports manually for visual follow-up.

## Independent targeted QA

Terminal verdict on exact application source `296a13ba6`: **scoped PASS**, no remaining blocker. Source review caught two route/state issues in the first draft; both were repaired before the frozen source: report date selection after a review deep link, and preserving the review component when clearing that link.

- The accepted browser run used only the explicit local API export identified above. The initial incorrectly bound export was rejected and is not acceptance evidence.
- At 320px and 390px, real local daily-report GET data rendered summary/outlook; document width equalled the viewport. Reports opened by default, both tabs switched, history opened/closed and selecting a date fetched by-date. Week selected weekly/latest. PDF/More options and the generation action were present; no PDF export or generation was invoked.
- Real local data contained no review records and no KPI scores. Separate synthetic GET-response states demonstrated score `63/100`, opening/closing a report section and retention of open review #991 across Reports → Trade reviews. Weekly evidence started collapsed. These positive score/review states are synthetic UI evidence, not real-account content acceptance.
- Automatic assistant-chat requests: 0. Non-GET proposal/analytics requests were intercepted; no generation/import/save/message or backend write was performed by QA.
- Local screenshots: `/tmp/mobileqa-report-320.png`, `/tmp/mobileqa-report-390.png`, `/tmp/mobileqa-report-states-320.png`, `/tmp/mobileqa-report-states-390.png`.

Deep-link parameter handling and review preservation after clearing the route were additionally source-reviewed; no independent native interaction or protected production matrix was performed.

No main merge or production deployment. This mobile UI evidence does not accept FINN content, trading behavior, native OS larger-text rendering or Android native behavior.

## Subsequent physical iPhone check

The user opened Reports on the same installed build. Standard click calls still failed, but documented native drag calls worked: normal drags scrolled, and a 1px drag activated read-only controls. This resolved the earlier remote-input blocker for this bounded Build check; no application change or new build was needed.

- Directly observed report heading, tabs, period controls, date/history/actions, summary, outlook, full section rows and the on-request reflection area within the device width. Long report prose wrapped; content beneath the floating composer remained reachable by scrolling.
- Opened/closed an Automation report section; switched Reports / Trade reviews and back; opened/closed weekly review evidence; viewed the empty closed-trades state and collapsed import entry. No actual review dossier was available, so native dossier editing/state retention is not accepted by this check.
- Selected an older daily report and observed its date/content load; selected Week and Month and observed corresponding dated report content. Quarter showed an explicit no-report state and disabled PDF. Restored the latest daily report afterwards.
- PDF download for the available weekly report reached the native share sheet with a PDF document and file-size display. Dismissed the sheet without choosing a recipient or sharing/saving externally. This confirms reaching native export handoff, not PDF page-by-page content correctness.
- Opened/closed More options and observed the generate action; did not generate, import, save a note/lesson, activate a bot, place an order or send a model message. Automatic loading calls were not network-audited. No private screenshots, account amounts, contact names or report prose were added to the repository.

This is Build's direct physical-device UI evidence, separate from independent local browser QA and FINN production/content acceptance. Dark mode and native larger-text settings remain untested. The device was left on the latest daily report with options closed.
