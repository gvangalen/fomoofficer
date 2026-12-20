# Feed alignment and shared mobile surfaces

Application source: `0761bf1e07c74eb844a38be59b5727a20c0a4063`, on draft PR #1791.

## Changes

- Conversation history is a single aligned list: explicit left-aligned title/date, flexible text column with minWidth0, bounded two-line title, and reserved trailing space for chevron/loading. The header wraps on narrow screens. Existing history reads, ownership, selection, open/new conversation handlers remain unchanged.
- Both scroll/static ScreenContainer paths use the shared background color instead of a hardcoded light-blue canvas. The light page base is white; dark palette is unchanged. Neutral Plan advice uses the same standard surface/border as other cards. Controls, selected states and semantic status accents retain their roles.
- Inline bot details omit the duplicate bottom-page explanation button. The global composer remains. The reused modal component's default explanation action is unchanged; independent QA found that the existing bot-detail modal is not currently wired to open, so modal reachability is not claimed or repaired in this visual task.

## Build evidence

- TypeScript passes; lint: 0 errors, 80 existing warnings.
- Existing mobile suite: 111 passed, 0 failed.
- Web, iOS and Android Expo exports pass. Exports are bundle checks, not native runtime acceptance.
- Signed iOS Release build succeeds; strict codesign verification passes.
- Native bundle SHA256: `8f084eabd4a5aec2385914388da365b21f8797adc77fa5d093dd59e67af6a83f`.
- Latest native artifact is ready at `/tmp/fomo-mobile-design-iphone-build/Build/Products/Release-iphoneos/FomoOfficer.app`. Installation is pending: the phone was locked in the previous check and the latest device probe returned CoreDevice4016 (unavailable). Physical iPhone UI acceptance is not claimed.

## Independent targeted QA

Independent targeted QA: **PASS on frozen source0761bf1e0**.

- At 320/390px, Portfolio, Analyse, Plan, Bots, CFO, Report and Settings have the same outer base in light (`rgb(255,255,255)`) and dark (`rgb(2,6,23)`). Document width equals viewport on all checked routes.
- A synthetic long title, substituted only in the conversation-list GET response while retaining an actual owned ID/detail, wraps to two bounded lines. Title and date both align left at x44 within row x12..308/378. Existing conversation detail GET200 opens and closes; zero message POSTs.
- Inline details with two real disposable local bots have zero duplicate explanation buttons and one global composer. The composer opens/closes with the visible page context `Automatisering · BTC`. This is not a claim about a specific selected bot ID or CFO answer quality.
- QA intercepted all non-GET background requests before the isolated backend; no backend mutations reached it in this UI run. No feed marking, new message, bot/order or protected production fixture was used.
- The pre-existing bot-detail modal is not wired to open; unchanged modal default help is only source-preserved, not runtime-accepted.
- Screenshots: `/tmp/mobileqa-0761-history-320-light.png`, SHA256 `ed115bcf8619bc5c2399e34b1c2081f11278b3816ee9caba0fb719266c314dc1`; `/tmp/mobileqa-0761-history-390-dark.png`, SHA256 `2c7b7709738e6d71e858ab064c8509976b9cd512d0e4d3cb5fba36676adbd43d`; `/tmp/mobileqa-0761-bot-inline-320.png`, SHA256 `7e884edbc81d1b2bd68f69e36134134a1e023ba6537ada04189324a608cd0b1f`.
- Physical native screens remain unverified; the signed artifact is ready as recorded above.

No main merge or production deployment is part of this followup. This report does not imply CFO content acceptance or full mobile functional parity.

## Native followup

The later physical iPhone inspection and installation supersede the earlier unavailable-device state; see `iphone-visual-review-2026-12-20.md`. That report separates the native0761 observations from the final7cc4 color-only correction and its on-device recheck.
