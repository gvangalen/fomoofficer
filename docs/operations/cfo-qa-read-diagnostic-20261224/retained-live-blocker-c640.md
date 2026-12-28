# Independent live QA — c640 READ provenance blocked

**Deployed SHA:** `c640300785b01be6cb9c060c5e38575b5546d056`.

**Terminal verdict: BLOCKED / UNTESTED.** The approved protected `read_coach_canary` provenance workflow did not complete its single harmless READ case. The unchanged 14 question families and four precursor turns were not started. No CFO content or READ route is accepted on this SHA.

## Measured, sanitized evidence

- Independent public TLS checks found backend health and frontend HTTP 200 on the exact SHA; remote main matched. Main CI and the latest explicit QA-only Ops AutoDeploy were completed successfully. These are identity prerequisites, not content acceptance.
- Protected ordinary-SID `auth_preflight` workflow **51550367633** passed: `/api/auth/me` HTTP 200, one session created, final revocation and same-token reuse HTTP 401, business fixture writes 0. Sanitized artifact SHA-256 `71b0c40442b5a31aa2f41401ec35ac5c3eb43c023a4189c5a1cb8f793779ac24`.
- The harmless encrypted READ provenance workflow **51550860583** finished failure. Sanitized artifact SHA-256 `786a1d91cc39b8663ee1224435979ec4c0d16d62e04b69cac91f6a71b7e8aec4`. Its same-session auth preflight returned HTTP 200; `finally` revoked and verified reuse HTTP 401. One case was planned and attempted; zero completed. The retained row is `in_progress` / `interrupted_attempt`; the report has `qa_read_runner_unavailable`, `INCOMPLETE`, no terminal status, no GET/SSE parity, no owner-effect after snapshot. The encrypted answer file is empty. No answer or source trace was available for grading.
- Both fixture action and safe execution flags were false. No protected identity, key, manifest or answer is included here.

## What the public runner proves

The runner writes an `in_progress` checkpoint immediately before the first product POST ([run_cases](/Users/gvangalen/.codex/worktrees/cfo-qa-sid-release-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py:3650)). The retained checkpoint proves the attempt reached that boundary; it does **not** show whether the POST was sent, accepted, or followed by a later read. `product_calls_executed=0` is derived from completed result rows and is not an independent network-call witness. The successful pre-case owner-state snapshot and missing post-case snapshot bound the failure to the case execution interval.

For `read_coach_canary`, the public `qa_read_runner_unavailable` category masks the exact `RuntimeError`/`ValueError` in [profile_error_category](/Users/gvangalen/.codex/worktrees/cfo-qa-sid-release-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py:294). Neither the sanitized artifact nor workflow log retains an exception class, stack or stage. An exact causal claim is therefore **not yet measured**. The protected SID repair itself worked through auth and revocation; the READ answer path has not been demonstrated.

## Boundary

QA stopped before the full matrix. There was no selected retry, manual token/API bypass, fixture refresh, protected data disclosure, or production mutation by QA. Build needs a source-level, privacy-safe diagnostic that identifies the failing stage/type without exporting content, followed by independent source/security review and a new exact deployment. The existing production workflow on c640 remains red and must not be reclassified as a content failure or a READ success.
