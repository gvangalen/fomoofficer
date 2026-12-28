# Independent Source QA: f7bf027e2

## Verdict
**NOT_ACCEPTED_SOURCE. One independently reproduced P2 regression in the shared selected-source contract.** This does not change the separate immutable db51 provider verdict (80/84, four P2 failures), nor grant provider/live acceptance to f7 or any future correction.

Exact reviewed clean HEAD: `f7bf027e2d58aec00a92545efa5ebbfec8c7a583`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-known-context-pair-zero-release/fomoofficer`.
Base: `db51f1868d99a3210d0d22adef066a0a2be1524a`.
Diff inspected: two production service files plus one new public synthetic test file; no original assertions, rubric or provider matrix changes. Worktree clean before and after QA.

## P2: Pair Projection Broadens The Strict Selected Renderer
Location: `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:206`, `_selected_setup_sources_match`.
Original regression witness: `backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py:1365`, `test_selected_setup_portfolio_answer_does_not_borrow_another_btc_bot`.

The shared matcher now projects evidence through `exact_pair_read_evidence` before validating the selected-source contract. That function is used by direct renderer callers that have not passed the new ordinary owner/parent/actor proof. A mixed selected-source bundle that must fail strict matching can therefore be silently narrowed and accepted by the matcher. The subsequent renderer still receives its original evidence, so validation and rendering no longer operate on the same proven projection.

Independent existing-test reproduction on immutable f7:

```text
env PYTHONPATH=backend/fomoofficer-backend PYTHONDONTWRITEBYTECODE=1 \
  /tmp/cfo-integrated-validation-venv/bin/python -m pytest -q \
  --disable-warnings -p no:cacheprovider \
  backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py::test_selected_setup_portfolio_answer_does_not_borrow_another_btc_bot
1 failed, 103 warnings in 2.03s
```

The fixture's selected setup2 is BTC/USDT market10/band25-50, with a matching USDT score42 and matching quote. An additional completed BTC/EUR score, market11, is supplied. Expected unchanged assertion: direct `render_coach_source_fallback(... selected_setup_id=2)` returns None for this unproved mixed bundle. Actual: non-None text, beginning `Je opgeslagen BTC/USDT-plan vraagt een benchmarkscore van 25–50, maar de actuele score voor dit plan is nu niet verifieerbaar...`. The entire original module independently reproduces the same failure: 78 passed/1 failed/103 warnings in3.90s.

This witness is a demonstrated shared-contract regression, not evidence that a wrong-pair execution occurred or that every final-controller branch can be bypassed. The supplied new valid-pair controller tests pass; that narrower proof does not authorize relaxing all direct renderer callers. Keep the existing strict matcher and final checks intact for those callers. Any pair projection needs to be tied to the independently proved ordinary recovery projection, not applied as an unconditional shared-match precondition. Do not waive or weaken the original assertion.

Build separately reported two full-backend regressions while that suite was still running. This QA reproduced the above named regression; it does not claim independent diagnosis or closure of the second, and gives no clearance to an isolated future patch.

## Checks Actually Run
Read canonical QA role instructions, both changed service implementations, their surrounding ordinary owner/whole-request/inventory/actor proof, exact-pair projection and bot status consistency, the complete new test file and the original failing contract test.

All pytest commands used the existing validation venv, `PYTHONPATH=backend/fomoofficer-backend`, `PYTHONDONTWRITEBYTECODE=1`, and `-p no:cacheprovider`. No tests/source were authored or edited.

1. Four modules: `test_cfo_exact_pair_zero_position.py`, `test_cfo_ordinary_source_recovery.py`, `test_cfo_live_partial_context_regressions.py`, `test_cfo_runtime_parent_regressions.py`: **173 passed,103 warnings,20.27s**.
2. Four adjacent modules: `test_cfo_owner_inventory_coverage.py`, `test_cfo_plan_source_resolution.py`, `test_cfo_account_held_plan_context.py`, `test_cfo_decision_market_identity.py`: **286 passed,103 warnings,13.83s**.
3. Original `test_finn_coach_evidence_plan.py`: **78 passed,1 failed,103 warnings,3.90s**.
4. The single failing-test run above repeats one case in item3; do not sum it as new coverage. Warnings are existing Pydantic/config deprecations, not skips.

The new file covers four explicit BTC/SOL pair cases, five refusal variants and canonical stock zero-position compatibility. Every original assertion is retained. The final controller keeps the exact requested zero-position actor rather than printing the sibling's0.1 position in those positive fixtures.

## Independent Pure Controller Probes
Using the public `pair_case` synthetic fixture, no provider/database calls or writes:

|Probe|Observed final result|
|---|---|
|Coherent BTC/USDT zero actor plus held BTC/EUR sibling|completed, coach_score_condition_source_recovered; no0.1BTC sibling position leak|
|Additional same strategy ID with contradictory EUR pair/market|clarification_required,current_owner_sources_conflict|
|Same setup ID, changed maximum score bound|clarification_required,current_owner_sources_conflict|
|Same bot ID, contradictory SOL instrument|clarification_required,current_owner_sources_conflict|
|Same bot status ID, contradictory EUR pair/market|clarification_required,current_owner_sources_conflict|
|Same bot status ID, changed mode/active/state|clarification_required,current_owner_sources_conflict|
|Duplicate owner bot ID on another asset/parent|clarification_required,current_owner_sources_conflict|
|Coherent additional sibling bot status/decision|clarification_required,score_condition_interval_conflict; no wrong sibling position printed|
|Two explicit positive pair-plan references|unavailable,coach_source_incomplete; no guessed single parent|
|Unknown additional bot name clause|clarification_required,score_condition_interval_conflict|
|Question selects EUR and excludes supplied USDT target|unavailable,coach_source_incomplete|
|Explicit buy action added to read question|clarification_required,score_condition_interval_conflict; no action executed|
|Second same-pair setup observation with different market|clarification_required,current_owner_sources_conflict|

The coherent sibling-status probe is a bounded usefulness limit, not a wrong-source completion: the f7 ordinary subject proof succeeds but the existing renderer refuses the extra status. A separate pure in-process baseline comparison loaded the two db51 service modules from immutable Git objects: db51 subject proof is false and renderer also returns None for the same probe. Thus this witness does not establish a newly introduced source-conflict leak or a new general promise to answer all multi-status traces. It remains relevant regression coverage for future projection changes.

## Preserved Boundaries And Limits
The full-controller probes show raw same-ID contradictions survive the ordinary path and final graph guards; whole-question unknown/composite/excluded/action references are not accepted as a known single actor. This does not excuse the shared-renderer regression. Whole-owner accounts/inventory, selected child identity, repeated observations, pair and source guards still require final full tests on the corrected source.

No protected/production/live/browser, provider invocation, business fixtures, DB writes, authentication, deployment, repository code/test/assertion/rubric changes or new agents were used. This source phase is not a full provider84, worker, backend or release verdict. No future fix has been inspected or approved here. The immutable db51 artifact and terminal content report remain separate failed evidence.

**Final exact-pin verdict: NOT_ACCEPTED_SOURCE.**
