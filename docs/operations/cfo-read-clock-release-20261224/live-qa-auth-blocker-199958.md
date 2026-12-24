# Independent live QA: blocked before the READ matrix

## Verdict

**BLOCKED / NOT ACCEPTED** for deployed `199958e4cb4c4f1042aa41bdababa7338bf9e4ec`. The approved protected `read_coach_canary` runner did not reach its first harmless provenance question. All 14 required question families and four precursor turns remain **UNTESTED** in production. No content pass is inferred from the local runs or from technical preflight.

## Measured evidence

- Public backend health and frontend build information returned HTTP 200 and the exact deployed SHA. The checkout and release marker matched it.
- Standalone protected `auth_preflight` workflow **51538943000** passed: normal SID authentication, session revocation and reuse denial. Sanitized artifact SHA-256 `102176a7e31465155b13f8959b9eab96009f41dd451d2ce361b8d5e7a0539177`.
- Harmless READ provenance workflow **51539499582** failed before cases: `planned_count=0`, `attempted_count=0`, `completed_count=0`, no encrypted answer evidence, and no owner-effect snapshot. Its `qa_owner_preflight` passed with HTTP 200 and revoked reuse HTTP 401; its subsequent `auth_preflight` returned HTTP 401. Sanitized artifact SHA-256 `5ed6c54b85773c3be9c435f650c70efcd385268766f432fbe0d849a19b7a83c1`.
- No READ provenance, provider response, answer, order, bot activation, or effect parity was evaluated. The observed `business_fixture_writes=0` pertains to the successful owner SID preflight only; there is no completed matrix effect snapshot.

## Source explanation

The canary runner first creates an ordinary owner-bound SID session in `_qa_read_auth_session` and proves it through `fixture_session_auth_preflight` ([runner](/Users/gvangalen/.codex/worktrees/cfo-read-clock-release-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py:1981)). It then calls `issue_fixture_token`, which invokes `qa_issue_finn_token.py`, and tests that bearer on `/api/auth/me` before entering the profile ([runner](/Users/gvangalen/.codex/worktrees/cfo-read-clock-release-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/scripts/run_finn_production_qa.py:4553)). The issuer creates a JWT without an `sid` or `auth_refresh_sessions` row ([issuer](/Users/gvangalen/.codex/worktrees/cfo-read-clock-release-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/scripts/qa_issue_finn_token.py:116)). Ordinary access authentication requires a nonempty `sid` backed by an active owner-bound session ([auth](/Users/gvangalen/.codex/worktrees/cfo-read-clock-release-evidence-20261224/fomoofficer/backend/fomoofficer-backend/backend/utils/auth_utils.py:223)). This source mismatch explains the measured 401. The failing response body and any protected identity were not used for this conclusion.

## Boundary and next gate

QA did not substitute another token, disable TLS, change the protected manifest, retry a selected case, or call production APIs outside the approved workflow. The approved workflow needs a source fix that uses a valid ordinary SID session for the entire canary while preserving revocation, owner isolation, encryption, and read-only effect checks. After independent source/security review and deployment of a new exact SHA, QA must rerun identity/auth, harmless READ provenance, then the complete unchanged live matrix. The present SHA has no live content verdict.
