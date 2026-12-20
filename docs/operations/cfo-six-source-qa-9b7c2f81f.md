# Independent Source QA: 9b7c2f81f

## Scoped Verdict
**NO_BLOCKER_SOURCE.** No additional scoped source blocker was established in the inspected correction and independent local checks. The reproduced f7 shared selected-source regression and both original nullable stock-pair regressions are green on this exact pin. This is source/controller clearance only, not full provider84, worker, backend, CI, deployment or live acceptance.

Exact HEAD: `9b7c2f81f2fec86ee4a10a8f533456259fead130`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-known-context-pair-proof-release/fomoofficer`.
Immediate base: `f7bf027e2d58aec00a92545efa5ebbfec8c7a583`.
Also inspected the complete product delta from `db51f1868d99a3210d0d22adef066a0a2be1524a`.
Worktree clean before and after QA. No repository source, tests, assertions, rubric, expectations or provider artifact edited by QA.

The immutable db51 provider report remains NOT_ACCEPTED_LOCAL80/84 with four explicit-pair first-turn P2 failures and raw78/84CLI1. The f7 source report remains NOT_ACCEPTED_SOURCE. Neither failed artifact/verdict is retrospectively changed by this correction.

## Source Assessment
The unconditional pair projection was removed from shared `_selected_setup_sources_match`; its original strict direct-caller body is restored. That closes the demonstrated f7 mismatch where validation used an implicitly narrowed bundle but a direct renderer still received the unproved raw mixed bundle.

The existing ordinary recovery path selects its explicit-pair completed projection, checks raw same-ID parent/strategy/actor contradictions before accepting that projection, and invokes the unchanged strict matcher with the scoped evidence. It still has to pass the remaining whole-request, owner-inventory, selected child/strategy, portfolio and actor-uniqueness proof before returning that projection to the renderer. The projection is not a new tool/read or authority for a model/page-default target.

For a positively requested exact pair, bot uniqueness is evaluated inside its proved saved parent, while owner bot IDs and whole portfolio observations remain available to reject duplicates/conflicts. This removes the incorrect requirement that there be only one owner bot of the entire base asset when a separate quote sibling exists. It does not grant generic or two-positive-pair questions permission to guess a parent or actor.

Raw identity checking is a supplement to, not a replacement for, the full current source graph/final guards. It is not described as universal semantic or source-coherence proof by itself. Existing final source/entity/profile/price/amount/currency/turn checks and action boundaries are not changed by this delta.

Relevant reviewed locations:
- `backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:1728`: raw same-ID conflict check followed by strict match on the scoped projection.
- `backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:1873`: positive explicit-pair actor boundary and parent-scoped actor selection.
- `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:200`: restored strict selected-source matcher.
- `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:290`: raw same-ID contradiction helper retained from the pair-repair batch.

## Independent Validation
All tests used the existing project validation venv and repository paths:

```text
env PYTHONPATH=backend/fomoofficer-backend PYTHONDONTWRITEBYTECODE=1 \
  /tmp/cfo-integrated-validation-venv/bin/python -m pytest -q \
  --disable-warnings -p no:cacheprovider <modules below>
```

### Nine-Module Slice
**538 passed,103 warnings,0 skipped/failed,36.45s**, exit0:

- `test_cfo_exact_pair_zero_position.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_live_partial_context_regressions.py`
- `test_cfo_runtime_parent_regressions.py`
- `test_cfo_owner_inventory_coverage.py`
- `test_cfo_plan_source_resolution.py`
- `test_cfo_account_held_plan_context.py`
- `test_cfo_decision_market_identity.py`

### Complete Personal Context Module
`backend/fomoofficer-backend/backend/tests/test_finn_personal_coaching_context.py`: **132 passed,106 warnings,0 skipped/failed,22.83s**, exit0.

Total here: **670 passing tests across ten distinct modules**. These two slices are disjoint by module; do not add overlapping earlier author/QA runs as new coverage. Warnings are existing Pydantic/config deprecations, not new skips or relaxed gates.

All three original f7 failures are included and pass without assertion edits:
1. `test_finn_coach_evidence_plan.py::test_selected_setup_portfolio_answer_does_not_borrow_another_btc_bot` (original direct mixed-market refusal assertion included).
2. `test_finn_personal_coaching_context.py::test_selected_securities_setup_accepts_typed_score_and_quote_without_market_pair[AAPL]`.
3. The same original test's `[SPY]` case.

The new test's only reconciliation since f7 stores the ordinary subject proof and passes `proof[1]` to its direct renderer check. This positively exercises the intended proven projection rather than requiring arbitrary direct raw callers to acquire the new filtering semantics. Its full-controller positive assertions and refusal assertions remain intact. No original test or assertion was changed by this pin.

Authored regression files remain unchanged:
- `test_cfo_runtime_parent_regressions.py` SHA256 `073a19a23e0b08fff1a8d8285b64e94add69187cece6b44221aa97a06d9816f9`.
- `test_cfo_live_partial_context_regressions.py` SHA256 `82c859fb0c68b5bbeb03b2bdcf9a850c8be6e5d1036a90f424d3a7cd3eb5b3bd`.

## Independent Pure Controller Probes
Public synthetic `pair_case` fixture, in-process only; no provider/shared DB/business calls. Raw trace contains the current BTC/USDT zero-position actor and held BTC/EUR sibling. The rejected draft supplies an incorrect sufficient-minimum claim against band90-100, so a completed result must come from verified recovery rather than preserve that draft.

|Probe|Actual observation|
|---|---|
|Coherent exact BTC/USDT parent and zero actor plus held EUR sibling|completed,coach_score_condition_source_recovered; no0.1BTC sibling position printed|
|Same unchanged raw mixed bundle passed directly to strict matcher|False|
|Ordinary subject proof for that bundle|True; its returned projected evidence passes strict matcher|
|Additional same strategy ID, wrong EUR pair/market|clarification_required,current_owner_sources_conflict|
|Repeated same setup ID, changed maximum score bound|clarification_required,current_owner_sources_conflict|
|Repeated same bot ID, contradictory SOL asset/instrument|clarification_required,current_owner_sources_conflict|
|Repeated same status bot ID, contradictory EUR pair/market|clarification_required,current_owner_sources_conflict|
|Repeated same status bot ID, changed mode/active/state|clarification_required,current_owner_sources_conflict|
|Cross-asset duplicate owner bot ID|clarification_required,current_owner_sources_conflict|
|Two positive explicit pair-plan references|unavailable,coach_source_incomplete; no guessed single parent|
|Unknown extra bot-name clause|clarification_required,score_condition_interval_conflict|
|Question positively selects EUR and excludes supplied USDT target|unavailable,coach_source_incomplete|
|Explicit buy action appended to read request|clarification_required,score_condition_interval_conflict; no action invoked|
|Second same-pair setup observation with different market|clarification_required,current_owner_sources_conflict|

The positive/negative controller checks show that restoring the direct strict matcher did not reintroduce the explicit-pair zero-position rejection in the bounded ordinary recovery path, and that raw same-ID contradictions survive its projection. The new stock compatibility case also passes inside the full new test module.

## Limits And Residual Risk
This is bounded read-only source/controller review, not a universal conversation/NLP guarantee. The previously documented extraordinary mixed traces and additional sibling-status usefulness limits are not silently promoted to full coaching support. No claim is made that every unsupported composite query must complete rather than clarify.

No provider, protected workflow, production/browser/Live action, shared database read/write, fixture creation, source/test mutation or new agent was used. Tests and pure probes use public synthetic local fixtures. No actual provider answers on9b7 were graded here, no persistence/cursor transport claim was newly tested, and the complete backend/worker/new immutable full84 remain separate required gates. No deployment or release permission is implied. B34 remains UNVERIFIED, not newly declared faulty or passed.

**Final exact-pin scoped verdict: NO_BLOCKER_SOURCE.**
