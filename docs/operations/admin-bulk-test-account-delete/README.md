# Bulk selection for admin test-account cleanup

User request: select and delete multiple disposable test accounts together instead of repeating single-account confirmation. Based on main 123b03d4b7cc593ad4dd38100e020dc1a90b99a3. Implementation and local validation only; no production deployment or account mutation is included in this task.

## Behavior

Select individual eligible displayed accounts or all eligible accounts on the current page (maximum 50). Only inactive role-user accounts with reserved test addresses expose selection. Search/filter/page/refresh clears selection. The modal captures immutable IDs and email addresses, lists every selected address and requires both an exact count phrase and permanent-deletion acknowledgement.

Requests run sequentially through the existing authenticated/CSRF-protected individual DELETE route. No new backend route or database behavior. The backend rechecks every account, retaining all original protection, Live-data, active-work, owner-reference, limits and audit rules. Every account is a separate transaction: later refusal cannot undo earlier deletions. Exact `{id, deleted: true}` is required before counting a success. 404/409 refusals permit continuation; auth/rate/network/server/ambiguous-response errors stop the remaining requests. No mutation replay or automatic retry; a 30-second timeout means an unknown outcome, not rollback. Unmount or changed actor stops scheduling after the in-flight response. The result list remains until explicit dismissal, then the overview refreshes even after no confirmed successes.

## Validation and boundaries

18 targeted tests passed, including captured selection/50-account limit/eligibility, partial results, stop behavior, malformed success, unmount/auth generation, actual transpiled fetchAuthInternal and actual admin DELETE helper (401/CSRF non-replay, initial normal CSRF bootstrap, preserved single-account default retry, timeout). Dependencies of those client transport tests are stubbed; they do not prove a real server authentication session.

Build browser tested the actual admin React component with a disposable in-memory fake HTTP API only: three selected accounts, an active account excluded, exact phrase plus acknowledgement, two deletions and a protected 409 refusal, with continuation to the next account, results and refresh. No production account inspected or changed, no protected FINN runner. The existing backend is byte-identical; its prior real PostgreSQL deletion-safety evidence remains separate historical evidence, not a new bulk backend test. Independent QA browser/source and final canonical build/export results are recorded after completion.

The temporary local public probe route and fixture origins are excluded from the final source and export. Independent Security NO_BLOCKER_SOURCE is retained in security.md. This work does not resolve or accept any separate CFO content/runner defect, and does not change mobile/ops/workflows.

Independent QA repeated page selection, filter reset, full sequential phrase typing, acknowledgement gating, Cancel/focus restoration, the disposable partial-deletion flow, result-button focus and refreshed empty selection: PASS. Eighteen targeted Node tests also passed independently. Temporary probe removed and both local fixture/dev servers stopped before the final build.

Final canonical frontend typecheck and production build/export completed successfully. Independent QA ACCEPTED_LOCAL report SHA2563536b41f55d8f5e561f092ab1f468314fa25766b6eea742c9f35a0941edffc41. Security NO_BLOCKER_SOURCE report SHA25616ba9695b06c00095a3f1420715911b16c053c6a8a602a1d731d04b85e395b7a. Pagination at50, network interruptions and auth changes are covered by source/unit evidence, not a physical browser interruption trial. PR CI remains a separate pending gate; no merge or deployment authorized in this task.

Independent frozen artifact QA NO_BLOCKER_FROZEN_ARTIFACT on application source55e228aa70a28a88696359fa3ee802d7184b9c0f: all eight reviewed source hashes match; 708 HTML and 1108 RSC references are complete; no probe, fake email or local fixture origins exported. Compiled bulk modal/count phrase/results and preventReplay→auth/CSRF flags plus timeout wiring verified. Report SHA2566f43ef636405b10071a97ef4ad05f96256bf92f19c42bec845734f6dd3aee325. Final candidate adds only this documentation to that tested application.
