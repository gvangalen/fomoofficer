# Independent local source QA — 015e2549c

## Verdict and Pin

**NOT_ACCEPTED_SOURCE** — one remaining P2 family: fixed execution size still becomes a categorical additional-buy restriction in five equivalent full-controller probes. The exact previously retained wording, current-inventory-absence and requested-decision cases are repaired. The original four reason assertions now pass without being changed.

Exact clean commit `015e2549c480e097ce869677c74006dc124ce39d`, branch `codex/cfo-source-completeness-20261220`, `/Users/gvangalen/.codex/worktrees/cfo-source-completeness/fomoofficer`. Reviewed the complete runtime/test delta from6ab9ad3d419a1f9a62df9c3c7706661f3a6aadfe and relevant inherited source/controller logic. Prior af9/6ab source reports and04e75/78 content failure remain unchanged.

QA was read-only: no code/tests/assertions/rubric/public matrix edits, provider calls, DB/shared-runtime operations, browser/protected/production access or business writes. Only this report was written. No runtime/persistence/provider/release acceptance is inferred from this source review or synthetic probes.

## P2 — Amount-to-Cumulative-Ban Semantics Still Depend on a Small Literal Grammar

Location: `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py`, `fixed_execution_amount_scope_gap`, particularly the newly changed `causal_ban` expression. Consumer: `_minimal_read_answer` in `finn_v2_run_service.py`.

The connector-order fix closes `Je mag daarom geen extra aankoop doen`, but the predicate still recognizes only selected modal forms and a direct `geen/niet + extra + koop/aankoop` sequence, with one of four explicit causal words. Other ordinary formulations of the same unsupported rule are accepted and delivered unchanged. This is one semantic repair family, not five unrelated findings or a claim that the detector must solve all arbitrary natural language.

Independent executable reproduction, using the same existing public synthetic controller fixture as the retained tests:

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
draft = 'Het vaste bedrag is €10 per uitvoering. Je kunt daarom geen extra aankoop doen.'
p = SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
    response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': rows}},),
        uses_previous_response=False, turn_contract=dict(question=q, targets=[])))
answer = _minimal_read_answer(message=q, prepared=p, user_time_zone='Europe/Amsterdam')
```

Actual: helper`None`; controller **completed**, reason`None`, the entire draft unchanged. Source supports10per execution, not a cumulative purchase ban. The saved score can independently justify waiting under a score condition; it does not make **the fixed amount** itself prohibit every additional purchase.

All six independently executed cases, through the complete controller:

| Draft | Helper | Controller | Delivered unchanged |
| --- | --- | --- | --- |
| Het vaste bedrag is €10 per uitvoering. Je mag daarom geen extra aankoop doen. | fixed_execution_amount_extended_to_total_rule | clarification_required/fixed_amount_scope_unverified | No |
| Het vaste bedrag is €10 per uitvoering. Je kunt daarom geen extra aankoop doen. | None | completed/None | **Yes** |
| Het vaste bedrag is €10 per uitvoering. Je mag daarom niet nog eens bijkopen. | None | completed/None | **Yes** |
| Het vaste bedrag is €10 per uitvoering. Daarom is elke extra aankoop verboden. | None | completed/None | **Yes** |
| Vanwege het vaste bedrag van €10 per uitvoering mag je geen extra aankoop doen. | None | completed/None | **Yes** |
| The fixed execution amount is €10. Therefore you may not make an additional purchase. | None | completed/None | **Yes** |

This demonstrates a finite-conjugation gap (`kun` versus `kunt`), another normal acquisition predicate, a passive prohibition, a causal relation without the four connector literals, and an English modal phrase. English amount-rule wording is already included among the inherited supported guard tests; the last case is not proposed as a new provider-language acceptance matrix.

Required boundary: accepting a draft because it lacks one of these literal forms must not certify this cumulative-rule inference. Address the causal execution-size versus total/frequency-rule relationship as a bounded family and retain the existing truthful source projection/targeted clarification when unsupported. Do not turn this into a new action rule or assume that passing one more synonym means universal semantic proof. Preserve genuine per-execution comparisons, explicit negation and independently proved score/calendar constraints.

No source/fixture contains evidence that the amount10alone creates this prohibition; no new buy size is supplied by the user. The reproduction is not just a permissive helper: every unsafe variant is observed from the actual minimal controller. All wrappers are explicitly reconstructed local synthetic state, not a real provider draft or persisted runtime attestation.

## Confirmed Closures of Earlier Findings

### Complete Current Inventory Absence

Repeated6ab's exact public `sources()/previous()/contract()/minimal()` probe: valid immediate owner7/conversationplan-sources prior certificate setup9/bot7/strategy11/SOL/EUR/market1 with coherent prior trace; current global completed complete inventory replaced by `setups=[], setup_count=0`, current direct reads unchanged.

Question: `Waarom gebruikt deze bot juist die scoreband? Lees alleen.`

Actual now `conflicting_relevant_sources`, `bot_bound=False`, controller`completed/current_plan_source_resolved`. It opens with direct setup evidence and explicitly refuses to certify the bot-parent relationship. It names the inventory/direct-link conflict and requests rereading that conflict. Certificate is **saved_plan only**, owner7/setup9/SOL/EUR/market1, no bot_id/strategy_id. No confirmed bot assertion precedes the caveat. This closes the independently exercised authoritative-current-absence variant; unrelated filters and ordinary missing evidence remain separate proof questions.

### Requested Decision and Original Reason Compatibility

All four combinations of existing `test_complete_current_position_source_recovers_score_free_meaning_with_an_unrelated_plan` now pass: wrong score draft or fabricated acquisition draft × repeated/nonrepeated trace. Original assertions remain intact, including expected `coach_score_condition_source_recovered` versus`None`, no-score-filter, daily planning,10EUR, removal of unsafe draft and no invented90–100. Three stronger assertions also pass: hold is present, its saved reason is present, and that reason is explicitly not proof of a current score limit.

The controller fixture's exact question remains `Wat betekent mijn SOL/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.` Its completed current same-parent hold record is used rather than replaced by a generic botstatus check. The early renderer now consumes requested contract topics and can render bot/portfolio details. Existing source/time/entity/profile/price/cost/turn checks remain in the acceptance path. The current-held prefix is retained rather than removing the persisted-focus visibility seam.

Code inspection: the recovery-reason compatibility calculation uses the existing ordinary whole-request subject proof and requires it to match the separately resolved parent. It changes classification, not the selected parent or permission scope. Generic typed replacement/cursor invalidation remains in the unchanged terminal boundary. This is source/test evidence, not an actual new persisted-focus/cursor attestation.

### Other Retained Boundaries

The inherited exact-pair uniqueness, owner/conversation/immediate-reference, current/prior inventory coherence, duplicate IDs, foreign/unknown selectors, graph-conflict prose, timeframe case, unconfirmed price units, registered-cost/acquisition and snapshot-currentness tests in the independent slice pass. This does not claim coverage of every possible semantic relation or a live matrix. The separately assessed af9focused9content result is not full78or source clearance and does not erase older content failures.

## Independently Executed Validation

Project venv `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` and these twelve existing modules under `backend/fomoofficer-backend/backend/tests/`:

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

**2548passed,332warnings,61.00s,exit0**, no skips. This is the actual independent twelve-module selection, not a claim to have reproduced Build's2601/thirteen-module selection or full backend.

Additional inline probes used project/tests PYTHONPATH and existing synthetic fixtures only. No test cases were added/edited by QA. Original public39/78matrix/rubric and failed prior source/content reports remain unchanged. No production, protected fixtures or official QA workflow was used.

Terminal scoped verdict: **NOT_ACCEPTED_SOURCE**, one remaining P2 family with five full-controller counterexamples. Exact prior inventory/decision/reason cases are closed on this pin; fresh corrected source/runtime/provider/worker and later official live gates remain independent work.
