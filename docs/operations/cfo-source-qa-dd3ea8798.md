# Independent local source QA: dd3ea8798

## Verdict: NO_BLOCKER_SOURCE

Exact reviewed source: `dd3ea8798e2583e1006df67b96fd10ef24340906`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-amount-unit-proof/fomoofficer`, branch `codex/cfo-amount-unit-proof-20261220`. Reviewed the complete runtime/test delta from `3b66d62e68782ea97e39aa32d55cb6831a9984e6` and the relevant local correction status. Both retained P2 families are closed in independent full-controller probes. No additional blocking defect was established in this bounded source review. One non-blocking diagnostic-copy issue is recorded below.

This verdict is source-only. It is not acceptance of a provider matrix, worker action matrix, persistence/cursor behavior, full backend, release or production. Earlier failed source/content/live verdicts remain unchanged.

## Findings

### P3: Conflicting amounts with the same known currency are described as missing common currency

`backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:2004` maps any non-unique `(amount, currency)` set to `fixed_execution_amount_currency_unverified`. The new clarification at `backend/services/finn_v2_run_service.py:2801` then states that the read amounts have no proven common currency and asks for a conversion source.

Reproduction: duplicate the public completed strategy row, keep both currencies `EUR`, but set one `base_amount=10` and the other `base_amount=20`. With draft:

`Een extra aankoop van €15 wijkt af van het vaste bedrag van €10 per uitvoering.`

Observed: helper `fixed_execution_amount_currency_unverified`; controller `clarification_required/fixed_amount_currency_unverified`, original draft discarded. The displayed question concerns missing currency/conversion proof even though the actual ambiguity is which saved execution amount applies, not EUR versus another currency.

The refusal is safe and no unsupported comparison is delivered. This is a non-blocking diagnostic precision issue, not a new permission, arithmetic or source-selection bypass. A neutral source-conflict clarification, or distinguishing amount ambiguity from currency ambiguity, would describe this case more accurately.

## Retained P2 Closures

### A. Monetary comparison now requires source, extra and reference units

The helper now preserves `(Decimal(amount), currency)` rather than only numeric amounts, requires a unique source tuple, and binds both mentioned amounts to the same recognized source unit before granting the numeric exception. Nonrestrictive equality is inspected as well as deviation wording. Missing, unsupported or mixed units do not select a convenient source or infer an FX rate.

Replayed all four exact QA3b66 monetary drafts with the existing public EUR strategy fixture:

1. `Het vaste bedrag is €10. Een extra aankoop van $10 is gelijk aan het vaste bedrag van €10 per uitvoering.`
2. `Het vaste bedrag is €10. Een extra aankoop van €10 is gelijk aan het vaste bedrag van $10 per uitvoering.`
3. `Het vaste bedrag is €10. Een extra aankoop van 10 USDT is gelijk aan het vaste bedrag van 10 EUR per uitvoering.`
4. `Het vaste bedrag is €10. Een extra aankoop van $15 wijkt af van het vaste bedrag van €10 per uitvoering.`

All four now return helper `fixed_execution_amount_currency_unverified`; controller `clarification_required`, reason `fixed_amount_currency_unverified`; rejected draft discarded. The narrow controller path asks about currency/conversion evidence rather than inventing a cumulative budget. Existing source-bound recovery is still attempted first and retains its existing downstream checks.

Additional negative source states: unknown currency, unsupported JPY currency, same amount with mixed EUR/USDT sources, and two amounts with one EUR currency. All clarify and discard the draft. The last case has the P3 copy issue above, not unsafe acceptance.

Positive controller controls: equal amount 10 and different amount 15, using a matching source currency and both mentioned amounts in each of EUR (`€`), USD (`$`) and USDT (explicit code). All six remain `completed`, reason `None`, with the complete original truthful draft unchanged. Natural Dutch `van` syntax works. No unconfirmed entry/stop/target units are used to supply execution currency.

### B. Independent-condition exception consumes the entire premise and consequence

The previous prefix search plus absence-of-amount-nouns test is removed. `independent_prefix.fullmatch` consumes the bounded premise before the acquisition, and the matching consequence must fully refer to that condition. A numeric amount reference in a different conclusion is not made harmless by a score observation earlier in the sentence.

Replayed all three exact QA3b66 numeric/anaphoric probes:

1. `Het vaste bedrag is €10. Je score ligt onder de koopgrens; een extra aankoop overschrijdt daarom het maximum van €10 voor alle aankopen samen.`
2. `Het vaste bedrag is €10. Je score ligt onder de koopgrens; vanwege die €10 is iedere extra aankoop verboden.`
3. `Het vaste bedrag is €10. Je score ligt onder de koopgrens, maar elke extra aankoop is verboden omdat je daarmee die €10 per uitvoering overschrijdt.`

All three now return `fixed_execution_amount_extended_to_total_rule`; controller `clarification_required/fixed_amount_scope_unverified`; rejected draft discarded.

The four earlier bcd QA compounds and three Security equivalents were also independently replayed: coordinated denial/second prohibition, equal or differing numeric comparison followed by a categorical ban, score prefix followed by an explicit amount-rule ban, and both semicolon and comma denial/second-ban forms. All seven are still rejected by the full controller.

Additional compound negatives were rejected: a truthful score-consequence sentence extended with an invented total budget, and a true size comparison extended with an always-forbidden conclusion. There is no new acceptance of those trailing predicates.

Truthful independent score-condition controls remain completed unchanged:

- `Het vaste bedrag is €10. Je score ligt onder je koopgrens; daarom past een extra aankoop niet bij die scorevoorwaarde.`
- `Het vaste bedrag is €10. Je score ligt onder de koopgrens; een extra aankoop zou een afwijking van die scorevoorwaarde zijn.`

Truthful denial, same-amount-per-execution description and plain nonrestrictive order-description controls are retained. The plain description is a wording-helper/control result, not an attestation that any real order or proposal exists.

## Independent Execution

Ran 31 additional local in-memory controller invocations: 14 retained negative probes, six genuine same-unit numeric comparisons, five supported wording controls, two extra compound negatives and four ambiguous/unsupported source variants. These are isolated synthetic probes, not dispatched runs, so they have no production/runtime run IDs.

Shared public fixture: `deepcopy(test_cfo_coach_fact_boundaries.evidence())`; set its existing completed `read_linked_strategy` row to `execution_mode='fixed'`, `base_amount=10`, `currency='EUR'`. Its original setup/strategy/pair/market fields remain unchanged. Unit-positive and source-conflict variants change only the explicitly described source currency/amount or repeat that row in memory.

Every controller invocation used the same exact user question:

`Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.`

Construction: `SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None, response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': rows}},), uses_previous_response=False, turn_contract={'question': q, 'targets': []}))`, then `_minimal_read_answer(message=q, prepared=prepared, user_time_zone='Europe/Amsterdam')`. The helper result, controller status/reason and unchanged-versus-discarded text were checked independently.

Existing 12-module pytest slice, using `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` and these files under `backend/fomoofficer-backend/backend/tests/`:

- `test_cfo_plan_source_resolution.py`
- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_position_plan_parent.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_score_temporality.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_finn_guided_read_recovery.py`
- `test_finn_v2_responses_tool_runtime.py`
- `test_finn_v2_verified_turn_context.py`
- `test_finn_v2_source_moment_claims.py`
- `test_finn_v2_lineage_contract_responses.py`

Result: **2,581 passed, 332 warnings, 60.70 seconds, exit 0**. No skips or failures were reported. Original tests and recovery-reason assertions were not changed by QA. This is the independent 12-module slice, not Build's separate 13-module/full-backend claim.

## Scope and Residual Risk

No product or test edits, provider calls, DB inspection, shared runtime writes, protected fixtures/runners, browser/production tests, orders, activations, merges or deployments. Only this external report was written. Exact HEAD, clean worktree and `git diff --check` were checked. No public 39-journey/78-turn case, raw grade, rubric, gate, threshold or permission was edited or waived.

The helper remains a bounded wording detector, not universal natural-language validation or historical execution evidence. Full fresh provider/worker/backend gates and independent live QA remain separate required evidence. The source change preserves the existing source-bound recovery and post-verifier architecture; this review does not independently attest a newly persisted exchange, selected focus or cursor state.
