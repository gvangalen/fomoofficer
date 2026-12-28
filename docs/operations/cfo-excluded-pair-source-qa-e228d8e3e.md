# Independent QA source review - LOCAL ONLY

Source: `e228d8e3e7b5c442c4373195dd165d5d2a354882`.
Baseline: live `566552e83e4e1b5d9dbe10ec25af9a801ac3032d`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.

Runtime/header source verdict e228d8e3e: **NO BLOCKER FOUND in that scoped delta**. Harness76057d655 had the P2 below; **closed on c06b77c87d9da3e55f45d76617a32a1dfb655da2**, with no new blocker found in the correction. This is not content-matrix, production or release acceptance. Earlier live NOT_ACCEPTED remains unchanged.

## Findings

No concrete P0/P1/P2 blocker found in the e228 runtime/header change or corrected c06 harness. The historical760 harness P2 and its independently verified closure are retained below.

The changed source-only recovery now uses the existing positive-pair parser rather than all literal pair mentions. The narrow additional entrance requires one positive supported pair, another excluded literal pair, and an explicit score/benchmark topic. This retains useful facts for the exact correction instead of selecting the excluded market or dropping all useful evidence.

The header separately filters the same directly preceding exclusion terms. Genuine two-positive-pair comparisons remain two-pair labels. Latest user question remains the header input; this does not restore old page selection as an implicit requested market.

Completed-read filtering, exact pair membership, score availability, numeric bounds, positive exact-int market identity, repeated-read agreement, oldest-source qualification, require_facts and locale boundaries remain intact. Missing selected scores cannot be replaced by an available excluded score. Conflicting selected values are omitted. Disagreeing clocks produce an unknown-oldest-source qualification rather than a fabricated time; existing downstream source verifiers remain responsible for accepting or rejecting the complete answer.

The caller paths and full source/entity/profile/price/turn-contract verification were inspected. No new status allowlist, early verification bypass, owner read, action capability, source-age policy, portfolio narrowing, linked bot/plan mutation or auth change was added. Account-wide portfolio semantics and legacy bot binding logic are unchanged. This source review does not prove a model will never independently emit an unwanted excluded-pair analysis on another route.

## Independently Executed Checks

- Backend existing file: `env PYTHONDONTWRITEBYTECODE=1 /tmp/cfo-integrated-validation-venv/bin/python -m pytest -q -p no:cacheprovider backend/fomoofficer-backend/backend/tests/test_finn_v2_source_moment_partial.py`: **53 passed**, 103 existing/import deprecation warnings, exit0.
- Frontend existing file: `node --test tests/finn-workspace-shell.test.mjs`: **17 passed**, exit0. Node module-type warning observed; no test failure.
- Five additional in-memory pure checks, no test files changed: missing positive read, conflicting positive score values, unavailable positive score, conflicting positive clocks, and real EUR/USDT comparison. All passed. Exact correction did not cite the excluded EUR score; conflicting clocks did not invent an oldest moment; real comparison retained both values.

The shared worktree HEAD advanced to harness commit `76057d65543649cea1c93b5316c0621b91a9d21a` during review. A comparison of the four reviewed runtime/test files against e228d8e3e was empty. Existing generated frontend out changes were left untouched. Thus the executed targeted slices used the reviewed source content; this is not an attestation of the separate running Build provider process.

## Harness Addendum76057d655 - P2

File `backend/fomoofficer-backend/backend/scripts/run_cfo_coach_quality_matrix.py`, lines322-323 and460-466, with post-run comparison around478.

Recording a copy of the actual submitted workspace hints before dispatch is appropriate grader provenance and is not an answer-derived oracle or a threshold change. However, the new `expected['workspace_request_context']=dict(hints)` is included in `before=business_digest(expected)`. The later `business_digest(snapshot(user['id']))` has no such key. `business_digest` excludes other oracle/context-only keys but not this new one. Consequently identical business rows yield unequal digests and `checks.business_unchanged` becomes false for every successful turn, regardless of actual mutations. This prevents a trustworthy green58 technical gate and can misreport business writes.

Independent pure reproduction extracted only the existing `business_digest` function through Python AST (no harness main/import/DB/provider execution), using identical empty setup/bot rows before and after plus the new page context on the before side: `same_business_rows=True`, `business_unchanged_check=False`.

Required correction: exclude this non-business input-context field from the business digest, or calculate the before digest from the unaugmented business snapshot. Preserve the context in persisted expected evidence and grader input. Add a focused invariant that metadata-only context does not alter the digest while actual business-row changes still do. Do not waive `business_unchanged` or alter raw prior grades. No product fix or production operation requested by this finding.

## Coverage And Limits

Reviewed runtime/test/matrix diff against the stated baseline; original52 questions retained, three new two-turn correction journeys added (58 total). Did not independently judge the forthcoming58 provider answers or run a provider, HTTP/Celery matrix, full backend/frontend build, production test, protected workflow, fixture, sealed dataset or new agent.

Direct adjacent negation is the existing parser contract, not a new general natural-language negation grammar. Broader paraphrases, non-Dutch source recovery and unrelated routes are not newly proven by these tests. No claim of live UI restoration or browser-owner transport equality is made here.

Only this requested sanitized report was written by QA; no product/test/status/deploy changes. Full local content review and exact deployed-SHA live handoff remain separate gates.

## Harness c06b77c87 Re-review - P2 Closed

Exact corrective commit: `c06b77c87d9da3e55f45d76617a32a1dfb655da2`.

The before-dispatch `dict(hints)` is now stored under `expected['runtime_expectation']['workspace_request_context']`, rather than as an extra top-level business field. That existing metadata container was already excluded by business_digest; no exclusion list, threshold, grade acceptance rule, business mutation assertion or existing case was weakened. The input remains captured before run_gate and passed unchanged as part of expected evidence to the grader. It is not inferred from the answer.

Independent check: `env PYTHONDONTWRITEBYTECODE=1 /tmp/cfo-integrated-validation-venv/bin/python -m pytest -q -p no:cacheprovider --disable-warnings backend/fomoofficer-backend/backend/tests/test_cfo_coach_quality_matrix.py`: **11 passed**, 15 warnings, exit0. New regression proves metadata-only difference preserves the digest, while a genuine order-row addition changes it. Runtime services and header diff e228..c06 is empty.

The old760 failure is retained, not relabeled as a successful provider run. False business_unchanged values from that defective harness are not themselves proof of real business mutations. No new provider/full58/backendsuite/production test performed by QA for this re-review; final complete content evidence remains pending and must be judged separately.
