# Mobile test build 2 — measured release status

PR [#1794](https://github.com/gvangalen/fomoofficer/pull/1794) merged as `2d8951faf3de2145ce979e2b6767bb1d5515693e`. Frozen tested candidate `de51093a4f6be086e914cd65901d03c0ec362ae1` has an empty tracked diff to that main commit. Version 1.0.0, iOS build 2, Android versionCode 2. Evidence branch only; this document does not trigger another runtime deployment.

## Measured gates

- PR CI 50895632795: all five checks succeeded. Main CI 50897860317: all five checks succeeded. Both backend suites: 9,893 passed / 13 existing skips, first attempts. Mobile CI includes platform exports, typecheck/lint and chat tests.
- Independent source QA: 123/123 chat tests and scoped source clear. Independent Security: both binaries and exported IPA clear for limited device testing.
- Android Gradle Release assemble successful, minimum API 24 / target API 36 / ARM64. Signed iOS Release archive and IPA export successful; exact exported payload installed and launched physical iPhone. Test signing only; iOS profile expires 2026-12-26T12:06:47Z and APNs unavailable.
- Independent native QA ACCEPTED_NATIVE_LAYOUT: Android login keyboard at 320/393/432 dp and visible physical iPhone composer/keyboard. At 320 dp dismiss keyboard to reach login button. No authenticated Android Release flow in this final pass.
- Build physical predeployment observations: existing iPhone session/history preserved; Portfolio, Analyse chart/benchmark, Bots details and CFO composer fit observed width. Those requests used production 17e backend whose application bytes remain unchanged in 2d. No postdeployment authenticated content claim.
- Last Auto Deploy 50900744598 SUCCESS. At 21:17:02.143761UTC public backend/frontend HTTP 200 / exact 2d8951faf, backend status ok / build 21:15:17Z. Earlier transient 502 during deployment was not treated as success. Local Python certificate-store lookup failed; trusted system curl succeeded without disabling verification.

## Immutable application trees

- Backend `f05ee141aafc799db6127b658cfc069308d4c98b` and frontend `4dbbca1134af8ae542fb08b784929ea3400dfec5`: exact 17e.
- Mobile `925405a479234cfd2bbb3c66bb1050da8a893620`.
- Ops `430fb75e1724d42109b685db2f5ac1b46b0fb8de`.

## Scope and limits

Only three Android keyboard props, local interactive-worker role startup and build number metadata change. Existing local independent sync acceptance covers old/new conversations both directions with full answers, draft retention and owner/poll/SSE controls; preserved separately, not rerun as production acceptance. No new production chat, watchlist, order or settings write, bot activation or protected fixture. Broad CFO content failures from 17e remain open in their own task. Store publication, push, Android real hardware, arbitrary font scaling/rotation and a complete authenticated matrix are outside this measured result.

Final independent verdict: ACCEPTED_SCOPED_RELEASE for identity, source and measured native layout on exact live 2d8951faf. See release-qa.md (SHA256 5a1ffcd34a1a98e64bfc4e8149a529fc9b46c98997ad20ec4afc23e137f62cca). QA is terminal; no production QA remains active for this mobile scope. No new main push or candidate replacement during review.
