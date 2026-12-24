# Admin bulk test-account removal — independent Security source review

Verdict: NO_BLOCKER_SOURCE for the client-only current-page bulk flow. This is not production deletion or deployed/browser acceptance.

Reviewed controls:
- Only visible current-page inactive ordinary-user reserved test addresses are selectable. Snapshot is deduplicated, maximum50, and freezes id/email pairs; selection resets on search/filter/page/refresh.
- Modal lists the exact captured identities and requires a literal count-specific phrase plus permanent acknowledgement. Synchronous busyRef prevents overlapping submits; running modal dismissal is blocked.
- Requests use the existing individually authorized DELETE route sequentially. Every server-side protected-owner, active-work, dependency and confirmation guard remains authoritative. Backend/ops/.github have no tracked diff from the checked base.
- Bulk transport explicitly suppresses both existing 401 refresh replay and403 CSRF mutation replay, while preserving credentials and initial CSRF bootstrap. The30s timeout aborts the local request and reports unconfirmed outcome, never rollback or success.
- Success requires exact requested numeric id and deleted:true. Network/5xx/malformed-success/auth/rate errors stop further scheduling;404/409 refusals can continue. Remaining entries are not_attempted. No implicit retries or hidden selection growth.
- Alive/current-admin-actor checks run before each next request, limiting unmount/logout/context changes to at most the currently in-flight request. Closing after an attempted batch refreshes the overview even with0successes.

Independent validation: node --test tests/admin-test-accounts.test.mjs —18passed/0failed. Includes frozen identities, selection bounds, sequential partial results, auth/network/rate/5xx stops, malformed success, unmount/auth continuation guard and real transpiled fetchAuthInternal/API helper tests for no401/CSRF replay, initial bootstrap, timeout and unchanged default single-account retry behavior. Network responses in these tests are mocked; no production requests or account writes occurred.

No critical/high security finding confirmed. Nonblocking clarity:404/409 definitive refusals share the conservative unconfirmed label; the earlier top-level exception resubmit concern is now closed by a synchronous attemptedRef guard and disabled error submit state. No guarantee that abort cancels the server transaction; copy correctly directs manual refresh/review before a new selection.

No repository changes performed by Security. Remaining limits: component behavior reviewed in source, not a physical/browser automation test; no final immutable candidate or production release verified.


## Final minimal delta closure

NO_BLOCKER_SOURCE retained. Independently inspected the current component and parent: attemptedRef prevents any second execution even after unexpected top-level failure; busyRef still blocks dismissal while running; results close button receives focus; stable close callback reads current parent handler via ref. Parent loading condition preserves a running modal and its attempt latch during refresh. API/helper/test bytes remain identical to the earlier independently tested18-pass source; targeted tests were repeated18/18pass. Backend/ops/.github tracked diff remains empty. No browser/deploy/production-delete acceptance implied.

Observed UTC: 2026-12-24T16:46:51.323689+00:00

Reviewed current file SHA256:
```json
{
  "frontend/fomoofficer-web/components/admin/BulkTestAccountDeleteDialog.jsx": "7409d7d2e8774a72b5d8d4625c13ca4bad3277d3d6857406ca7872cfb9cf5665",
  "frontend/fomoofficer-web/lib/adminTestAccounts.js": "824ff5bd2229468239561fbb38ce0ce98f450e75e5dbc0467ea139b84cc5e736",
  "frontend/fomoofficer-web/lib/api/admin.js": "de6f1b73fcacb27f061206861fb85b5cb48696535421a402bec6a740cb77b8dc",
  "frontend/fomoofficer-web/app/(protected)/admin/users/page.jsx": "6c89b789cf92177d83f955c2d1fdb9126ccc3ee292f3e0c2df261169b7994e80",
  "frontend/fomoofficer-web/tests/admin-test-accounts.test.mjs": "80c7f92a8faadb5af4458e165f4ddd4221bff3f5fc6b9d632ad033b80b5fe952"
}
```
