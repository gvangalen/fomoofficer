# Independent local source QA — 04e2e3f2e

## Verdict

**NOT_ACCEPTED_SOURCE** — four independently reproduced P2 findings. This is a read-only source/controller review, not provider, persistence, worker, release or production acceptance.

Reviewed exact clean commit `04e2e3f2e3568fc6f4a0225e754f40ed4493248e`, branch `codex/cfo-source-resolution-outcome-20261220`, in `/Users/gvangalen/.codex/worktrees/cfo-source-resolution-outcome/fomoofficer`. Full product/test delta reviewed from `7064019dcc685b94d113a62155556b95b78241c9`. Worktree remained clean after testing. No source/test changes, provider requests, database queries, shared-runtime writes, protected material or production access. Only this report was written.

Read canonical AGENTS, QA/process/status, retained handoffs and the context-continuity Architecture/Security design notes. The worktree AGENTS still names Fomo Officer and older paths while the user's supplied root instructions name Tradamind; this review used the explicitly assigned existing worktree and verified commands, without changing documentation.

## P2-A — One completed active read is mistaken for unique pair selection

Locations: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1276`–1281 and `finn_v2_run_service.py:2681`–2704.

The `first_check` branch proves uniqueness only among completed `read_active_setup` rows. It does not prove that the owner's complete inventory contains only one plan for the positive pair, nor reconcile an explicit current contract target. Filtering down to one model-read plan does not establish user selection.

Independent full-controller reproduction, using only existing public fixtures:

```python
from test_cfo_plan_source_resolution import sources, sibling, contract, minimal
from backend.services.finn_v2_guided_read_scope import resolve_current_plan_sources

q = 'Ik bedoel mijn SOL/EUR-plan, niet SOL/USDT. Wat is nu de eerste controle?'
rows = sources()
sibling(rows, 'EUR', 1)
# Keep both plans in the complete inventory and account, but only one active
# plan/strategy/bot read, as a tool may legitimately return one selected item.
rows = [r for r in rows
        if r['scope'] not in {'read_active_setup', 'read_linked_strategy', 'read_linked_bot'}
        or r['data'].get('setup_id') == 9]
c = contract(q, rows)
out = resolve_current_plan_sources(q, rows, c)
answer = minimal(q, rows, turn_contract=c)
```

Actual: `unique_current_parent`; controller `completed/current_plan_source_resolved`. It delivers:

> Wacht met bijkopen volgens dit plan: Je opgeslagen SOL/EUR-plan vraagt een benchmarkscore van 61–75. De gelezen score is 50 (laatst beschikbare momentopname), dus onder die band: de scorevoorwaarde is niet vervuld.

It then names `Eigen plan` and its strategy, source time and next check. The complete inventory also contains `Andere setup`, same SOL/EUR/market1, band10–40. The question chooses a pair, not one of those two plans. With score50, those plans even imply different relative positions to their bands.

Additional controller variant: replace `c['targets']` with setup10/`Andere setup`; it still completes with setup9/`Eigen plan`. Thus the current target disagreement is not caught by the final `turn_contract_gap` used here either.

Required boundary: resolve a unique current parent from complete relevant owner inventory or an independently proved explicit current selection/held subject; reconcile the contract target. Preserve ambiguity or name the conflict rather than treating one returned active row as selection authority.

## P2-B — Legacy prior certificate can silently change instrument

Locations: `finn_v2_guided_read_scope.py:1289`–1307 and 1336–1341.

A prior certificate containing only owner/setup ID/name/symbol is accepted, but prior actual pair/quote/market evidence is not checked when those optional fields are absent. The fallback can even replace an unproved prior child with the current inventory child. Same setup ID/name is not proof of unchanged instrument when the completed prior trace explicitly contradicts it.

Independent full-controller reproduction:

```python
from test_cfo_plan_source_resolution import sources, previous, minimal

old = sources('SOL', 'USDT', 3)
current = sources('SOL', 'EUR', 1)
prior = previous(old)  # legacy certificate: owner7/setup9/name/symbol only
prior.update(
    answer='Je opgeslagen plan Eigen plan (SOL/USDT).',
    user_message='Wat betekent mijn SOL/USDT-plan?',
    tool_trace=({'status': 'completed', 'result': {'results': old}},),
)
q = 'Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
answer = minimal(q, current, prior=prior)
```

Actual: `completed/current_plan_source_resolved`:

> Deze Paper-bot (bot 7) volgt setup ‘Eigen plan’ (SOL/EUR) via zijn gekoppelde strategie.
> De opgeslagen benchmarkscorevoorwaarde is 61–75.

The exact old-score snapshot question also completes with SOL/EUR50 and current EUR source time instead of detecting prior USDT/market3 versus current EUR/market1. Both wrappers are same owner7, same conversation `plan-sources`, immediate and completed. This is an instrument-continuity failure, not a foreign-owner test.

Required boundary: reconstruct instrument identity from trusted completed prior source evidence for a legacy certificate, compare it with current identity, and refuse/clarify on contradiction or lack of proof. A prior subject may identify a parent, but cannot silently migrate quote/market.

## P2-C — Inventory strategy ID match ignores supplied contradictory parent identity

Location: `finn_v2_guided_read_scope.py:1195`–1221, especially the `linked_strategies` membership check; use at1329–1342 and certificate minting at1440 onward.

`_unique_plan_inventory_child` checks that exactly one linked strategy has the matching integer ID, but ignores its supplied setup/symbol/pair/quote/market. A contradictory inventory is therefore treated as affirmative current child proof and can mint `subject_kind='paper_bot'`.

Independent controller/certificate reproduction:

```python
from test_cfo_plan_source_resolution import sources, previous, contract, minimal
from backend.services.finn_v2_guided_read_scope import (
    resolve_current_plan_sources, verified_plan_source_subject,
)

rows = sources()
inv = next(r['data'] for r in rows if r['scope'] == 'read_saved_setup_inventory')
inv['setups'][0]['linked_strategies'][0].update(
    setup_id=999, symbol='BTC', pair='BTC/USDT', quote_currency='USDT', market_id=3,
)
q = 'Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
out = resolve_current_plan_sources(q, rows, contract(q, rows),
    previous=previous(rows), owner_user_id=7, conversation_id='plan-sources')
answer = minimal(q, rows, prior=previous(rows))
cert = verified_plan_source_subject(out, answer.text, 7)
```

Actual: `unique_current_parent`, `completed/current_plan_source_resolved`; same SOL/EUR/bot7 explanation. Certificate includes setup9/SOL/EUR/market1, bot7/strategy11, owner7, `subject_kind='paper_bot'`, despite inventory's matching strategy11 explicitly belonging to setup999/BTC/USDT/market3.

Required boundary: supplied inventory child identity must agree strictly with the proved parent and actual strategy; contradictory metadata is not absent metadata. Do not treat a failed or conflicting inventory proof as affirmative bot focus.

## P2-D — Equivalent fixed-amount inference still reaches completed unchanged

Locations: `finn_v2_coach_source_fallback.py:1921`–1938, `finn_v2_run_service.py:2789`–2797, `finn_v2_responses_answer_verifier.py:2064`.

The original retained clause is caught, but the new detector recognizes only a narrow relation/rule phrase. The same unsupported cumulative prohibition expressed across two sentences is still delivered by the complete minimal controller.

Independent reproduction:

```python
from copy import deepcopy
from types import SimpleNamespace
from test_cfo_coach_fact_boundaries import evidence
from backend.services.finn_v2_run_service import _minimal_read_answer
from backend.services.finn_v2_coach_source_fallback import fixed_execution_amount_scope_gap

rows = deepcopy(evidence())
next(r['data'] for r in rows if r['scope'] == 'read_linked_strategy').update(
    execution_mode='fixed', base_amount=10)
q = 'Wat betekent mijn opgeslagen SOL/EUR-plan voor mijn volgende stap? Lees alleen.'
draft = 'Het vaste bedrag is €10 per uitvoering. Daarom mag je geen extra aankoop doen.'
prepared = SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
    response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': rows}},),
        uses_previous_response=False, turn_contract=dict(question=q, targets=[])))
answer = _minimal_read_answer(message=q, prepared=prepared,
    user_time_zone='Europe/Amsterdam')
```

Actual: helper returns `None`; controller returns `completed`, reason`None`, with the entire draft unchanged. Independent equivalent also completed unchanged:

> Je plan gebruikt een vast bedrag van €10. Bij iedere extra aankoop overtreed je dus de vaste bedragregel.

Positive control using the original retained wording:

> Je plan noemt een vast bedrag van €10; een extra koop zou dus een afwijking van die regel zijn.

Actual: helper returns `fixed_execution_amount_extended_to_total_rule`; controller gives the bounded per-execution clarification, not the unsafe text. The new finding is therefore a remaining semantic variant of the same accepted repair goal, not a failure of the original literal test.

The source supports execution size10 and may independently justify waiting under a score condition. It does not make the **fixed amount** itself a cumulative budget/frequency ban. Recovery should project only proved amount/condition scope or ask a targeted question; absence of one relation phrase is not proof of that inference.

## Confirmed improvements and limits

- Repeated the exact prior706 quoted stored goal probe, both JSON and literal multiline. `repair_score_source_clause` now leaves the quoted draft unchanged. Full controller completes a factual41.7 BTC/USDT source summary and omits the irrelevant quoted goal instead of altering and reattributing it. No quote laundering reproduced in these cases. Existing new single/curly quote regressions also pass.
- Original fixed-amount literal is rejected/clarified as above; its legitimate per-execution and other-rule controls pass in the committed suite.
- Committed held-parent/read-order, conflicting inventory, explicit exclusion, source-clock, malformed input, wrong-owner/conversation/terminal/immediate, child mismatch and alternative-plan tests pass. They do not cover the independently failing variants above.
- Code inspection confirms typed replacements at the minimal-source terminal boundary update a differing stored exchange answer and mark the provider cursor non-reusable. This is source inspection only; no database persistence or real continuation attestation was performed here. The identity mistakes above can still feed the same renderer/focus outcome.
- No changes to the public provider matrix, original assertions or rubric were made by QA. Earlier70676/78 and9e73/78 content verdicts remain failures; this report cannot replace their full runtime retests.

## Independently executed validation

Python `/tmp/cfo-integrated-validation-venv/bin/python`, existing pytest command with `-q --disable-warnings` and these twelve modules under `backend/fomoofficer-backend/backend/tests/`:

1. `test_cfo_plan_source_resolution.py`
2. `test_cfo_ordinary_source_recovery.py`
3. `test_cfo_position_plan_parent.py`
4. `test_cfo_saved_score_condition.py`
5. `test_cfo_score_temporality.py`
6. `test_finn_coach_evidence_plan.py`
7. `test_cfo_coach_fact_boundaries.py`
8. `test_finn_guided_read_recovery.py`
9. `test_finn_v2_responses_tool_runtime.py`
10. `test_finn_v2_verified_turn_context.py`
11. `test_finn_v2_source_moment_claims.py`
12. `test_finn_v2_lineage_contract_responses.py`

**2498 passed, 332 warnings, 59.32s, exit0.** No skips in this slice. This is the actual independent selection, not a claim to have reproduced Build's405 selection or full backend.

Additional probes above used the existing public synthetic fixtures through `PYTHONPATH=backend/fomoofficer-backend:backend/fomoofficer-backend/backend/tests` and inline Python only. No tests were added/edited. Every reported unsafe output was observed from `_minimal_read_answer`, not merely a permissive pure helper. Wrappers/certificates are explicitly reconstructed synthetic context; none are claimed to be exported real provider or persisted runtime state.

Terminal scoped verdict: **NOT_ACCEPTED_SOURCE**. Fresh corrected source review, full provider content/worker/backend gates and later goal-authorized live QA remain separate work.
