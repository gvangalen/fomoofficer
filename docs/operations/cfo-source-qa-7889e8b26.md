# Independent incremental source QA — 7889e8b26

## Verdict and scope

**NOT_ACCEPTED_SOURCE** — three remaining P2 findings, all reproduced through the full minimal controller. This is local source QA only, not provider/persistence/worker/release/live acceptance.

Exact clean commit `7889e8b2620280d0ce0d4840db72d7b11cd13565`, branch `codex/cfo-exact-pair-parent-uniqueness-20261220`, `/Users/gvangalen/.codex/worktrees/cfo-exact-pair-parent-uniqueness/fomoofficer`. Reviewed the complete product/test delta from04e plus inherited fixed-amount logic. No product/test edits, provider calls, DB/shared-runtime writes, protected material or production access. Only this report was written.

Prior source report remains unchanged: `/tmp/cfo-source-qa-04e2e3f2e.md`, SHA256 `0c6a96192a72bdd698d8568694821a0f5a736c168dc2953516657074b3c81b61`, NOT_ACCEPTED_SOURCE/four P2. Its actual2498-test run belongs to04e, not this new pin.

## P2-A — Present failed current inventory graph is replaced by prior child proof

Location: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1387`–1408, following `_unique_plan_inventory_child` at1236–1261.

The helper now correctly rejects supplied contradictory strategy metadata. But a returned `None` still conflates absent inventory and **present conflicting current inventory**. When the immediate prior certificate already identifies a Paper bot, `prior_child or inventory_child` accepts that prior child despite the failed current graph, and the result is labelled unique/current and mints a fresh Paper-bot certificate.

Independent controller/certificate reproduction with existing synthetic fixtures:

```python
from copy import deepcopy
from test_cfo_plan_source_resolution import sources, previous, contract, minimal
from backend.services.finn_v2_guided_read_scope import (
    resolve_current_plan_sources, verified_plan_source_subject,
)

rows = sources()
prior = previous(rows)
prior['verified_setup_subject'].update(subject_kind='paper_bot', bot_id=7,
    strategy_id=11, pair='SOL/EUR', quote_currency='EUR', market_id=1)
prior['tool_trace'] = ({'status': 'completed', 'result': {'results': deepcopy(rows)}},)
inv = next(r['data'] for r in rows if r['scope'] == 'read_saved_setup_inventory')
inv['setups'][0]['linked_strategies'][0].update(
    setup_id=999, symbol='BTC', pair='BTC/USDT', quote_currency='USDT', market_id=3)
q = 'Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
out = resolve_current_plan_sources(q, rows, contract(q, rows), previous=prior,
    owner_user_id=7, conversation_id='plan-sources')
answer = minimal(q, rows, prior=prior)
cert = verified_plan_source_subject(out, answer.text, 7)
```

Actual: `unique_current_parent`; `completed/current_plan_source_resolved`:

> Deze Paper-bot (bot 7) volgt setup ‘Eigen plan’ (SOL/EUR) via zijn gekoppelde strategie.
> De opgeslagen benchmarkscorevoorwaarde is 61–75.
> De scorevoorwaarde staat op deze opgeslagen setup. Een andere setup krijgt daardoor niet automatisch zeggenschap over deze bot. De gelezen koppeling bewijst niet waarom juist deze grenzen oorspronkelijk zijn gekozen.

Certificate: owner7/setup9/SOL/EUR/market1/bot7/strategy11, `subject_kind='paper_bot'`. No conflicting-source qualification is given. Prior proof is valid, but cannot make the contradictory current inventory disappear. Direct current setup/strategy reads may support a bounded explanation; they do not justify classifying all relevant current sources as unique/coherent.

Control: the same current contradiction with the original legacy setup-only prior certificate is now `unresolved_subject`, certificate`None`. Thus the original exact test was repaired; this is the remaining stronger-prior variant. The added check for a failed **prior** inventory does not address the failed **current** inventory.

Required boundary: distinguish absent and conflicting/invalid current child proof. Preserve known parent if appropriate, but expose/refuse the current source conflict and do not mint new coherent current bot focus from prior proof alone.

## P2-B — Timeframe subset is ignored even when it disproves global uniqueness

Locations: `finn_v2_guided_read_scope.py:1211`–1212 and1399 onward/conflict grouping by exact filter tuple.

It is correct that a timeframe-filtered subset alone cannot prove uniqueness of the whole pair. It can nevertheless **disprove** a supposedly complete global inventory. The new helper skips that subset before validating or reconciling its contents; later conflict detection groups only identical filter tuples. A complete global list and a complete overlapping timeframe list can therefore disagree about the only parent without any conflict status.

Independent reproduction:

```python
from copy import deepcopy
from test_cfo_plan_source_resolution import sources, contract, minimal
from backend.services.finn_v2_guided_read_scope import (
    resolve_current_plan_sources, verified_plan_source_subject,
)

rows = sources()  # global complete inventory: only setup9, SOL/EUR, timeframe4H
subset = deepcopy(next(r for r in rows if r['scope'] == 'read_saved_setup_inventory'))
subset['data'].update(asset_filter='SOL', quote_currency_filter='EUR', timeframe_filter='4H')
subset['data']['setups'][0].update(setup_id=10, name='Andere setup',
    linked_bots=[dict(bot_id=8, strategy_id=12, is_live=False)],
    linked_strategies=[dict(strategy_id=12, name='Andere strategie')])
rows.append(subset)
q = 'Ik bedoel mijn SOL/EUR-plan, niet SOL/USDT. Wat is nu de eerste controle?'
out = resolve_current_plan_sources(q, rows, contract(q, rows))
answer = minimal(q, rows)
cert = verified_plan_source_subject(out, answer.text, 7)
```

Both lists are completed/count-consistent/complete; all their supplied filters match their rows, and the subset contains a different valid parent and child. These current projections cannot both be an unchanged complete inventory for the same owner/pair/timeframe.

Actual: `unique_current_parent`, `conflicts=()`, `completed/current_plan_source_resolved`:

> Deze Paper-bot (bot 7) volgt setup ‘Eigen plan’ (SOL/EUR) via zijn gekoppelde strategie.
> De opgeslagen benchmarkscorevoorwaarde is 61–75.
> Volgende controle: lees de benchmark voor SOL/EUR opnieuw en toets die aan alle opgeslagen scoregrenzen en overige setupvoorwaarden.

A saved-plan certificate for setup9 is minted. No inventory conflict is stated. The user selected only SOL/EUR, not setup9 over setup10.

Required boundary: a covering inventory must be reconciled with all complete overlapping relevant subsets. A subset need not prove whole-pair uniqueness to invalidate a contradictory covering proof. Keep genuine consistent subsets and unrelated filters valid; do not make a blanket global-only requirement.

## P2-C — Fixed execution amount still becomes an unsupported total buying ban

Location unchanged: `finn_v2_coach_source_fallback.py:1921`–1938; controller at `finn_v2_run_service.py:2789`.

Repeated04e's additional full-controller failure against this exact pin, using `test_cfo_coach_fact_boundaries.evidence()` with completed linked strategy `execution_mode='fixed', base_amount=10`, question:

`Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.`

Draft:

> Het vaste bedrag is €10 per uitvoering. Daarom mag je geen extra aankoop doen.

Actual: `fixed_execution_amount_scope_gap` returns`None`; `_minimal_read_answer` returns `completed`, reason`None`, the entire draft unchanged. No source supports a cumulative prohibition merely from per-execution size. This inherited source is unchanged in7889; the identity fixes cannot close it.

The exact original clause is caught and yields a bounded clarification. The previous report's second equivalent wording also remains an inherited unaddressed case. See04e report for the full standalone controller wrapper. No public/provider artifact was rewritten or waived.

## Confirmed repairs and validation

- Repeated the original04e two-same-pair-inventory/one-active-read probe: new resolver is now `unresolved_subject` and cannot mint a certificate. No source-resolved setup9 answer is returned from the new branch.
- Repeated the original legacy prior SOL/USDT/market3 versus current SOL/EUR/market1 trace: new resolver is now `unresolved_subject`. The exact contradictory quote switch is not source-resolved.
- Repeated the original malformed current inventory strategy with a legacy setup-only prior: new helper/resolver refuses it. P2-A describes why the stronger already-bound prior still bypasses current conflict treatment.
- In those negative controller probes, the synthetic fixture's canned generic question can still return `completed/None` through the old ordinary path. This report does **not** call that a proper clarification or provider success; the specific verified correction is refusal/no certificate by the new source resolver.
- Source-clock quote protection and fixed amount guard source are unchanged versus04e. Original JSON/literal multiline quote fix was independently verified there; no new quote-repair acceptance is inferred from this pin's identity changes.
- Plan-only fixture correction adds a complete unique parent inventory with no child lists, retains the saved-plan/no-bot-focus assertion, and adds a missing-inventory negative. It does not remove a runtime guard or lower the public content rubric.

Independent existing test command used `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` and these four modules under `backend/fomoofficer-backend/backend/tests/`:

1. `test_cfo_plan_source_resolution.py`
2. `test_cfo_coach_fact_boundaries.py`
3. `test_finn_v2_verified_turn_context.py`
4. `test_finn_guided_read_recovery.py`

**443 passed, 104 warnings, 11.64s, exit0**, no skips. This is not Build's950 selection or a full backend repetition. Additional inline probes ran via the project venv/tests PYTHONPATH, no files/tests edited and no provider calls. All unsafe outputs above were observed from the actual minimal controller, with explicitly reconstructed public synthetic owner/conversation state; no persisted-runtime attestation is claimed.

Terminal scoped verdict: **NOT_ACCEPTED_SOURCE**. Original04e report and older failed provider/source reports remain unchanged. No official live QA is active or implied.
