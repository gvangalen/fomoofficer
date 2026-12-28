# Compact Portfolio and editor corrections — build 8

This user-authorized client batch combines the three Portfolio editor corrections with the removal of duplicate metadata and explanatory paragraphs. Application source: `256b09c508fa2e7252b4eafd5dbe2fdab5110744`, based on main `3f3b154d5097251e8d80555e4d792b617aebebf1`. Backend, web frontend, ops and workflow bytes are unchanged at this stage. Final integration must preserve the coordinator's later main before deployment.

## Resulting interface

Portfolio emphasizes the current allocation, broker holdings and values. Duplicate retrieval/valuation timestamps, available-cash amounts and broker timing explanations have been removed. The value chart is labelled Portfolio value, with no paragraph underneath. Bot rows show concise names, environment and amounts: Live uses Positions; Paper uses Total value and keeps its distinct cash/positions breakdown. Unknown valuation and loading/error states remain explicit; data calculations, requests, environment and owner boundaries are unchanged. Transaction dates, unique reserved-cash information, explicit actions and confirmation controls remain.

The allocation editor has visible translated category labels and aligned percentage inputs. An existing goal uses edit-allocation copy; an unsaved CFO proposal remains a proposal. Closing an editor entered from Portfolio returns directly to Portfolio once, while ordinary Settings/trader entry stays in Settings. Busy-save guards and numeric validation remain unchanged.

## Measured validation

All six canonical mobile gates passed on the final source: typecheck, lint (0 errors, 78 existing warnings), test:chat (151 tests), Expo web/iOS/Android bundles. The nine meaningful editor cases cover labels/copy and actual Settings handler/effect behavior with hook/navigation doubles. They do not prove physical navigation or backend persistence. Independent source QA: NO_BLOCKER_SOURCE, 26 targeted tests passed. The QA documentation's older statement that no mobile tests are defined differs from the actual current test:chat script; verification used the actual script.

The actual Portfolio overview component was server-rendered with synthetic Live/Paper data and inspected at 390-pixel panel widths. Broker columns and bot value labels fit. Preferences and transfer components were stubbed in that partial preview; SVG rendering is approximate. This is supplementary layout evidence, not complete native or authenticated runtime acceptance.

The real signed iOS Release archive/export succeeded. Independent artifact QA: ACCEPTED_LOCAL_ARTIFACT. Strict codesign, source hashes, compiled new labels and route flag, production HTTPS and absence of known local test origins passed. Version 1.0.0/build 8 supports phone/tablet families. Signing/profile/keychain match build 7; the development profile retains its existing 26 December expiry. No TestFlight/store/distribution acceptance is implied.

Build 8 was installed normally in place and launched successfully on the connected iPhone. An independent exact-bundle query confirmed 1.0.0/build 8 and accepted install metadata. No uninstall, data erase or account action was performed. Physical build 8 editor navigation and visual behavior remain for the user’s testing; metadata does not imply physical functional acceptance.

## Release boundary

The user authorizes merge/deploy after the other task's current QA ends. Its earlier QA being terminal is insufficient: that task explicitly retains the slot for a diagnostic follow-up. No main merge or deployment has been performed for this branch. Before release, integrate its final main, preserve all diagnostic/runtime/evidence changes, require final exact-head and main CI, last Auto Deploy/public SHA proof, then bounded independent QA. Historical CFO-content failures remain separate. No profile, bot, order, chat or protected-fixture writes belong to this release QA.

Raw signing/device logs and the IPA remain in local private artifacts. Public evidence excludes production account identities, financial values and physical screenshots. Historical build 7 evidence remains in its separate directory.
