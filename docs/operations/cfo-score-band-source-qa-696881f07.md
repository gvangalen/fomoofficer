# Independent LOCAL source QA: 696881f07

Terminal verdict: **NOT_ACCEPTED_SOURCE**. One P2 remains: ordinary-coach typed recovery ignores unknown appositional/corrective plan names and substitutes the current resolved plan. The exact retained MSFT UTC and component-currentness failures are now rejected by the current source verifier. No provider, full-runtime or live acceptance.

Reviewed exact clean HEAD `696881f078efaef9d77cbaecb5a50744775c8b42` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`, complete scoped product/test delta from378 and prior handoffs. Read-only QA: no product/test edits, provider/API calls, database/business fixtures, protected material or production operations. In-memory public test fixtures only.

## P2: Residual name text does not have to be resolved before typed takeover

`backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:1646-1686` masks an owned/generic noun reference, then rejects residual plan/bot nouns and certain negative/history words. It does not affirm the complete object reference or require that unknown residual appositions are consumed. A punctuation boundary lets `mijn SOL/EUR-plan` become a bound placeholder while an unknown name remains unexamined.

Independently reproduced exact questions:

1. `Wat zou jij doen met mijn SOL/EUR-plan, genaamd Groei? Lees alleen.`
2. `Wat zou jij doen met mijn SOL/EUR-plan, “Groei”? Lees alleen.`
3. `Wat zou jij doen met mijn SOL/EUR-plan? Ik bedoel Groei. Lees alleen.`

Public source fixture has only setup9 **Eigen plan**, strategy **Eigen strategie**, exact SOL/EUR and available50 versus90-100. No source/entity namedGroei exists. All three nevertheless return ordinary proof for setup9. With the actual new recovery caller, `_minimal_read_answer` returns **completed / coach_score_condition_source_recovered** and renders this unsolicited substitute:

```text
Wacht met bijkopen volgens dit plan: Je opgeslagen SOL/EUR-plan vraagt een benchmarkscore van 90–100. De gelezen score is 50 (laatst beschikbare momentopname), dus onder die band: de scorevoorwaarde is niet vervuld. Eerst de eigen voorwaarden toetsen past bij je opgeslagen voorzichtige risicostijl.
- Plan: opgeslagen setup ‘Eigen plan’, scoreband 90–100; gekoppelde strategie ‘Eigen strategie’.
- Benchmarkscore voor SOL/EUR: 50 volgens de gelezen scorebron; oudste indicatorbron 2026-12-18 14:02:08 CET.
Volgende controle: toets bij de volgende beoordeling opnieuw of de SOL/EUR-benchmark binnen 90–100 valt, samen met de overige voorwaarden van deze setup.
```

The unknown requested name is neither acknowledged nor clarified. Existing source/entity/price/profile/turn verifiers accept the replacement because its facts correctly describe the resolved current parent; that does not prove that the user requested that parent. A complete singleton inventory is not authority to replace an unknown named referent.

Control `Wat zou jij doen met mijn SOL/EUR-plan Onbekend? Lees alleen.` correctly refuses proof and clarifies. Thus the failure is a real punctuation/apposition/correction boundary, not a request to recover every unsupported phrase or loosen identity checks.

Expected: before this canonical recovery, all requested object references, including quoted names/appositions and corrections after a generic pointer, must be positively resolved or cause the normal resolver/clarification to remain in control. Do not repair only by adding `genaamd` or `Groei` to a denial list. Keep the current strict source/parent/score/post-verifier requirements.

## Exact Read-Only Controller Probe

No new test file, monkeypatch or guard waiver:

```python
from types import SimpleNamespace
from backend.tests.test_cfo_ordinary_source_recovery import current_rows, contract
from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject
from backend.services.finn_v2_run_service import _minimal_read_answer

q = 'Wat zou jij doen met mijn SOL/EUR-plan, genaamd Groei? Lees alleen.'
rows = current_rows()
c = contract(q)
proof = ordinary_coach_recovery_subject(q, c, tuple(rows))
bad = 'Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.'
prepared = SimpleNamespace(response=SimpleNamespace(
    text=bad, tool_trace=({'result': {'results': rows}},),
    uses_previous_response=False, turn_contract=c),
    previous_response=None, locale='nl', proposal_analysis=None)
result = _minimal_read_answer(message=q, prepared=prepared,
    user_time_zone='Europe/Amsterdam')
print(proof[0] if proof else None, result.status, result.reason, result.text)
```

Observed `9 completed coach_score_condition_source_recovered` with Eigen plan text above. Repeated for the quoted-name and next-sentence correction variants with the same result. This deliberately exercises the new recovery contract when the resolved target is current9 but the original question contains an additional unknown referent; it does not claim that every FrontDoor invocation would choose9. The purpose of the new subject proof is precisely to refuse that takeover even when a model/default supplied a legitimate current target.

## Earlier Actual Source Failures Retested

Using immutable retained answer plus actual completed evidence, not rewritten drafts:

- Old70f `stock_equivalent/1` wrong22:46:58UTC body beside correct22:46:58CET footer: current696 `current_source_moments_supported=False`, diagnostics `score_measurement_basis_clock_mismatch`.
- Old378 `factual_score_positive_asset_excluded_other_pair/1`, `De drie onderdelen zijn als actueel geverifieerd`: current696 verifierFalse, diagnostics `score_snapshot_promoted_to_current`.

These are source-verifier replays, not fresh provider results or retroactive acceptance of either old artifact. Review confirms source-basis clocks remain distinct from report/read time, component pointer currentness is contextual and named quote/account subjects can reset the pointer.

## Single-Call Prelude And Other Source Review

- Position scope is server-owned from the existing affirmative whole current-position request proof and reset at FrontDoor entry. ReadExecutor performs active-instrument/inventory/Paper-position prelude within the same call before exact parent reads; no separate response route introduced.
- Generic model/page parent selectors are discarded for that proven position request. Missing/ambiguous parent suppresses bound setup/strategy/bot/history reads instead of defaulting to newest setup. Re-read parent/instrument mismatch marks evidence unavailable; score freshness metadata and plan-price source cache use only completed evidence.
- Existing Paper-only, unique positive position, complete exact inventory and strict setup/strategy/bot IDs remain. Current valuation does not become historical order-pair proof.
- User-written chart timeframe remains the only inventory timeframe; unsolicited model timeframe is removed. Existing tests assert both user4H/1D and absent-user-frame behavior.
- Account recovery now remains available with a coach plan, but still goes through complete valued account interpretation, cost/source/entity/profile/price/turn checks. Ordinary recovery retains these postchecks. The demonstrated selector P2 is not a missing numeric or owner verifier: it precedes them in request-identity proof.
- Reviewed typed replacement persistence boundary: minimal-source text replacement marks rejected provider exchange nonreusable when delivered text differs. This is code inspection, not a DB/cursor attestation.
- No further scoped source blocker established beyond the request-reference P2. In-progress local full gates are separate evidence and not accepted by this review.

## Validation Actually Run

Verified venv `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_position_plan_parent.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_score_temporality.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`

Result: **904 passed**,104warnings,14.77s.

Separately executed existing unchanged `test_finn_v2_responses_tool_runtime.py::test_multi_part_coach_question_binds_all_named_asset_sources`: **3 passed**,103warnings,1.38s. Total907 distinct tests independently run. Build's2491 focused and283 component results are not claimed as independently rerun.

Additional in-memory probes: three unknown-reference controller takeovers plus refusal control, and two exact retained source-verifier replays. No provider, SQL, auth or business writes.

## Limits

Local source/controller review only. No full backend, fresh provider78, worker action matrix, publicHTTP/SSE, live browser, authentication, protected fixture or persisted cursor/clarification attestation. All old source/content/live failures remain retained. In particular old378 all78 NOT_ACCEPTED_LOCAL68/78 is not relabeled by these local fixes. Fresh immutable artifacts and separate release/live gates remain required after the subject-proof correction.
