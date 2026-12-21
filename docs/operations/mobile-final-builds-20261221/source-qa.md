# Independent QA — mobile final-build candidate

**Scoped pre-native verdict: NO_SOURCE_BLOCKER.** Candidate `de51093a4f6be086e914cd65901d03c0ec362ae1` was reviewed read-only against `origin/main` on 21 December 2026. This is not an installed-device, production, or platform-export acceptance verdict.

## Source scope

The working tree was clean. Exactly five files differ from main:

- Three mobile `KeyboardAvoidingView` props select `height` on Android while retaining iOS `padding` and web `undefined`: `BottomSheet`, `FinnOverlaySheet`, and `LoginScreen`. These are the previously observed Android keyboard fixes, with no handler or data-flow change in this candidate.
- `ops/local-finn/finn-local.sh` sets `TRADAMIND_BUILD_SERVICE=celery-worker-finn-interactive` only on the local FINN worker start, matching the existing durable event-loop and warmup role guards. The API remains `backend`. The prior local wrong-role failure and repaired old/new conversation matrix are preserved in `/tmp/mobile-cfo-answer-repair-20261221/independent-qa.md`.
- `mobile/app.json` increments iOS `buildNumber` from 1 to 2 and sets Android `versionCode` to 2; bundle/package identifiers and displayed app version 1.0.0 are unchanged.

`git diff --check`, `bash -n ops/local-finn/finn-local.sh`, and the assertion that backend/frontend trees match `origin/main` all passed.

## Independent gates on exact candidate

Node 22 was used in `mobile/`:

- `npm run typecheck`: PASS, exit 0.
- `npm run lint`: PASS, exit 0; 0 errors, 80 existing warnings.
- `npm run test:chat`: PASS, 123/123 tests; 0 failures or skips.

No product or test file was edited by QA. No local or production chat message, order, bot, account, or protected fixture was touched during this review.

## Pending boundaries

Expo web/iOS/Android platform exports were intentionally left to the release/CI sequence while Gradle/CocoaPods bundlers run. Native signed build artifacts, actual `CFBundleVersion`/Android `versionCode` in generated packages, installation, startup, keyboard geometry, and iPhone/Android user-interface acceptance require separate measured evidence. The iPhone was unavailable at review time. Prior local functional acceptance cannot be promoted to production acceptance for this candidate.
