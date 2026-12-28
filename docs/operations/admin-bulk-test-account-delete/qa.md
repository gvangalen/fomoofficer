# Independent local QA — multiple test-account removal

Verdict: ACCEPTED_LOCAL for the reviewed source and targeted recoverable in-memory browser workflow. No scoped blocker found. Baseline123b03d4b7cc593ad4dd38100e020dc1a90b99a3; implementation is uncommitted at review. Source hashes are retained in /tmp/admin-bulk-independent-source-hashes.json. Backend tree10359608c09e09bbeedbdc77fdbe6044051bc2fd has no diff; no new bulk backend endpoint or real database change is involved.

Independent source/automated checks:
-18 new/existing selection, sequence and actual-transport harness tests passed, zero failures. Covered inactive reserved-address ordinary-user selection, frozen ID/email snapshots, max50/duplicates, sequential per-account processing,409 continuation, auth/network/5xx stopping, malformed success responses, unmount/actor generation stopping, CSRF/credentials retention, no bulk refresh/replay, old single-account behavior and bounded abort/unknown outcome.
-Reviewed parent selection resets on search/filter/page/load, stable close callback and callbackref lifecycle, frozen targets and per-dialog attempt latch. Parent keeps an active bulk dialog mounted while refreshing; results-close focus is explicit. No mutation hidden retries were added. git diff --check clean.

Independent Chrome observations, own tab17245997 on exact http://localhost:19102/public/admin-bulk-probe:
1.Select-page chose inactive19/20/21; active22 had no checkbox. Selected3 correctly enabled the bulk control.
2.Changing account-view filter reset all selected checkboxes and disabled selection0.
3.Frozen confirmation listed exactly those three fake emails. Sequential full count phrase retained focus in bulk-delete-confirmation; submit stayed disabled before acknowledgement. Cancel closed and restored opener focus while preserving the original selection.
4.Per explicit task permission, executed only the recoverable IN-MEMORY fake fixture:19confirmeddeleted,20protected409/unconfirmed,21confirmeddeleted. Summary2of3 and per-account outcomes were accurate;409 did not abort the third account. This is not a permanent real-account deletion: resetting the local fake server restores the fixture.
5.Results-close received focus. Closing refreshed the account list: only protected20 and active22 remained, all selection cleared, dialoggone. Own test tab closed; Build may stop fixture/dev and remove the probe before production build.

Limits: no production navigation, auth/account inspection or production POST/DELETE; no real PostgreSQL changes. Browser covered count/ack/cancel/partial409/results/refresh, not network/auth interruption or max50pagination; those are source/18-test evidence. Security review is separately owned. Temporary public probe and node_modules link were test-only/untracked, must not be committed/exported. Canonical build, final pin/export/CI and any later rollout require their own checks. No new release or CFO acceptance is claimed.
