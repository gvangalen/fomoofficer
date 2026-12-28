# Native iPad layout and iPhone build 3

This user-authorized client release adds native iPad device support, all four iPad orientations, responsive page gutters, readable chat/forms and two-column workspaces in wide windows. Compact windows retain the phone layout. The linked setup/strategy portrait wrapping defect found during native QA was fixed before acceptance.

## Immutable application source

- Base main/public backend/frontend: `2d8951faf3de2145ce979e2b6767bb1d5515693e` (public HTTP 200/status ok verified before this release).
- Accepted layout source: `eb79453b17ff6ad1d77d252383a0b391aaa64162`.
- Integrated application source: `09ed84f6a44a077a1c9f98ea5a781e1faf3e5247`.
- The integrated repository was byte-identical to accepted eb794 before changing only iOS buildNumber 2 to 3. Backend, frontend, ops and workflow trees exactly match base main; see [source parity](source-parity.json).
- iPhone artifact version 1.0.0 (3); development/sideload build, not a store release. Production HTTPS API is required in its embedded bundle. Signing/profile checks and device installation are pending, not inferred.

## Completed local evidence

Independent [native layout and keyboard QA](local-independent-qa.md) is scoped ACCEPTED, SHA256 `267fca214e30abe79f5afc787d4a93ae1ed955f020d479530241adce57087566`. Native iPad tests cover fullscreen portrait, landscape columns/rotation, long Analysis/Portfolio/Reports pages, linked plans and bot details, plus portrait and landscape visible software keyboard, input above keyboard, harmless unique local question and new visible answer. iPhone SE page/chat regression and 13 mini chat tests passed. Earlier red evidence is retained; the portrait Plan P1 was fixed and tested with a minimum readable-width assertion. Analysis scrolling uses the free page gutter rather than the interactive chart, preserving the swipe budget and visibility requirements. The XCTest harness retains its documented 3-second framework idle cap and ordinary hard timeouts; no hardware-performance claim.

Exact integrated source local gates: typecheck PASS; lint 0 errors/80 existing warnings; chat/service regressions 123/123 PASS; Expo web/iOS/Android bundles PASS. Previous native simulator Release build passed; the build-3 signed device archive is running. None of the Expo bundle gates alone proves native runtime behavior.

No affected backend/provider/action contract exists in this diff. No new FINN provider/action matrix or production fixture operation is implied. CI still runs the repository's complete unchanged backend suite and all standard jobs. This release does not accept or repair the separately open broad CFO content issues.

## Release and QA boundary

Phase: one draft client candidate; PR CI, merge, main CI, last Auto Deploy, final public SHA, signing validation and physical iPhone installation are pending. Build will verify only final deployment identity/HTTP availability, then hand the immutable identity to existing independent QA. Post-deployment evidence goes to a separate evidence branch and PR body; no docs-only runtime deployment during QA. Main/deploy slot was explicitly coordinated with the other CFO task.

No production messages, orders, bot activation, settings writes or protected FINN fixture runs are authorized for the bounded client checks. Existing signing IDs, Keychain/session behavior and safety gates are preserved. Physical iPad, true Split View, floating/split keyboards, other form keyboards and store/APNs distribution remain unverified. Local fixtures are synthetic and lack a connected Live broker/full populated report/PDF; no financial-content acceptance is claimed. Raw logs/results containing disposable local credentials remain private and are not committed here.
