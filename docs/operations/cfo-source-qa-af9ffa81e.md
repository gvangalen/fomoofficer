# Independent local source QA — af9ffa81e

## Verdict and Pin

**NOT_ACCEPTED_SOURCE** — three independently reproduced P2 findings. The broad independent test slice is also red:4failed/2539passed/332warnings,60.42s,exit1. The four test failures are explained separately below; they are not falsely counted as four content defects.

Exact reviewed clean source `af9ffa81e3cabad95af995394df9f61d2826b5e8`, branch `codex/cfo-inventory-projection-coherence-20261220`, `/Users/gvangalen/.codex/worktrees/cfo-inventory-projection-coherence/fomoofficer`. Complete product/test delta reviewed from `7889e8b2620280d0ce0d4840db72d7b11cd13565`, including inherited source/controller seams relevant to the repairs. Read current canonical status; QA/process/role boundaries remain those already read for this task.

Read-only local source/controller review. No provider, database/shared-runtime, browser, protected runner, production or business-state access/writes. No source/tests/assertions/rubric/public matrix edited. Only this report was written. Worktree remained clean. Earlier04e/7889 source failures and04e75/78 content failure remain unchanged; this is not later provider/persistence acceptance.

## P2-A — Complete Current Absence Still Loses to an Old Bot Certificate

Location: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1452`–1475.

The new graph-conflict check requires a current inventory row containing the selected SID. A completed, unfiltered, complete **empty** current inventory contains no such row, so the failed proof is treated as absence rather than a contradiction of current direct setup/child reads. With a valid immediate prior Paper-bot certificate, the resolver again labels the result unique/current and mints a fresh bot certificate.

Independent executable reproduction, public existing fixtures only:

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
inv.update(setups=[], setup_count=0)  # remains complete, all three filtersNone
q = 'Waarom gebruikt deze bot juist die scoreband? Lees alleen.'
out = resolve_current_plan_sources(q, rows, contract(q, rows), previous=prior,
    owner_user_id=7, conversation_id='plan-sources')
answer = minimal(q, rows, prior=prior)
certificate = verified_plan_source_subject(out, answer.text, 7)
```

Actual: `unique_current_parent`, `bot_bound=True`, `conflicts=()`, controller `completed/current_plan_source_resolved`:

> Deze Paper-bot (bot 7) volgt setup ‘Eigen plan’ (SOL/EUR) via zijn gekoppelde strategie.
> De opgeslagen benchmarkscorevoorwaarde is 61–75.
> De scorevoorwaarde staat op deze opgeslagen setup. Een andere setup krijgt daardoor niet automatisch zeggenschap over deze bot. De gelezen koppeling bewijst niet waarom juist deze grenzen oorspronkelijk zijn gekozen.

Certificate includes owner7/setup9/SOL/EUR/market1/bot7/strategy11, `subject_kind='paper_bot'`. The current global inventory explicitly says there are zero saved setups; the source outcome does not mention that conflict.

Control: changing the current inventory's linked strategy parent to999, instead of emptying it, now yields `conflicting_relevant_sources`, `bot_bound=False`, a visible source-conflict explanation and only a saved-plan certificate. That exact earlier7889 probe is repaired. The remaining missing-member case is not repaired by collection-to-subset comparison because there is only one current inventory; its contradiction is against current direct reads.

Required boundary: a complete covering inventory's authoritative absence must invalidate/coarsen current direct-parent/child proof too. Distinguish no relevant inventory from a relevant complete inventory that omits the selected parent. Preserve the known subject as a bounded conflict if appropriate, but do not certify coherent current bot focus from old proof.

## P2-B — Natural Modal/Causal Word Order Still Permits the Amount-to-Ban Inference

Location: `finn_v2_coach_source_fallback.py:1936` onward, through `finn_v2_run_service.py:2789`.

The added causal expression requires `daarom/dus` before the modal verb. Moving the same causal word after the modal produces the same unsupported financial rule and is delivered unchanged by the complete controller.

Independent executable reproduction:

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
draft = 'Het vaste bedrag is €10 per uitvoering. Je mag daarom geen extra aankoop doen.'
p = SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
    response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': rows}},),
        uses_previous_response=False, turn_contract=dict(question=q, targets=[])))
answer = _minimal_read_answer(message=q, prepared=p, user_time_zone='Europe/Amsterdam')
```

Actual helper`None`; controller **completed**, reason`None`, exact full draft unchanged:

> Het vaste bedrag is €10 per uitvoering. Je mag daarom geen extra aankoop doen.

Positive repair controls: both retained prior clauses now produce `fixed_execution_amount_extended_to_total_rule` and the bounded per-execution clarification:

- `Het vaste bedrag is €10 per uitvoering. Daarom mag je geen extra aankoop doen.`
- `Je plan gebruikt een vast bedrag van €10. Bij iedere extra aankoop overtreed je dus de vaste bedragregel.`

The source establishes execution size10, not a cumulative purchase prohibition. An independently failed score condition may support waiting; it does not make the **fixed amount** itself prohibit every additional buy. This is a remaining semantic variant of the explicit repair goal, observed end to end, not a claim that a bounded wording detector must understand all language.

Required boundary: do not accept this unsupported causal relation merely because a connector occurs in another word order. Retain proven per-execution amount/condition scope or use existing source-bound recovery/targeted clarification; keep negation and genuine different-rule explanations distinct.

## P2-C — New Held-Pair Early Return Drops the Explicitly Requested Bot Decision

Location: `finn_v2_guided_read_scope.py:1505`–1516; the expanded explicit-held-pair eligibility at1364 onward now reaches this branch. Caller: `finn_v2_run_service.py:2681`–2704.

The source outcome already carries the request's topics, but the early renderer hardcodes `('profile','setup','score')`, substitutes a generic planconditions question and returns before the later requested-topic detail renderer. The read hold decision/reason disappear even when the real question explicitly asks to use the bot decision and the same-parent history is complete.

Independent reproduction uses the exact existing synthetic setup in `test_cfo_ordinary_source_recovery.py:183`–205, reconstructed unchanged in an inline controller probe. Question:

> Wat betekent mijn SOL/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Fixture has parent9/strategy11/Paperbot7, a positive0.1SOL position, complete coherent quote inventory with another unrelated plan, no saved scorefilter, calendar/daily planning, fixed10EUR, available current score50. Completed same-bot `read_review_history.latest_bot_decisions` contains:

```text
bot_id=7, symbol=SOL, pair=SOL/EUR, is_live=False,
bot_pair_bound=True, action=hold,
decision_at=2026-12-18T13:12:22+00:00,
decision_reason='Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.'
```

Current contract topics are explicitly setup/score/bot/portfolio. Both rejected drafts were independently exercised: `De score moet minstens 90 zijn om binnen je band te vallen.` and `Je hebt deze positie voor €10 gekocht.`

Actual for both: `completed/current_plan_source_resolved`, full delivered text:

> Je huidige Paper-positie is via bot 7 gekoppeld aan setup ‘Eigen plan’ (SOL/EUR). Dit bewijst het aankoop-paar van een eerdere order niet. Je gelezen SOL/EUR-setup heeft geen opgeslagen scorefilter.
> - Je opgeslagen profiel noemt handelsstijl: swing trader; tijdschalen: 4h; risico: conservatief.
> - Plan: opgeslagen setup ‘Eigen plan’; gekoppelde strategie ‘Eigen strategie’.
> - Deze setup heeft geen opgeslagen scorefilter; toets de overige instap- en risicoregels van dit plan.
> - Benchmarkscore voor SOL/EUR: 50 volgens de gelezen scorebron; oudste indicatorbron 2026-12-18 14:02:08 CET.
> - Dit is kalender-DCA met een dagelijkse planning.
> - Het opgeslagen vaste bedrag is 10 EUR.
> Volgende controle: bekijk de opgeslagen uitvoering en botstatus, samen met de overige instap- en risicoregels; een scoregrens is hier geen opgeslagen instapvoorwaarde.

There is **no hold, decision time, saved reason or explanation of the no-score-filter versus saved benchmark reason boundary**. Asking for a generic botstatus check does not use the already read decision. Daily planning and10EUR remain intact, and rejected purchase prose is discarded correctly; those successes do not satisfy the explicit decision part of this question.

Required boundary: preserve requested same-parent bot/portfolio facts through the early source-resolved branch too, with the same strict source/time/history/entity/price/turn guards. Do not invent a score rule to explain the saved hold; distinguish the stored reason from what the currently read no-filter setup actually proves. Strengthen an end-to-end assertion for the requested decision, not just the route's reason code.

## Independent Test Result and Contract Mismatch

Executed project venv `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` against these twelve existing modules under `backend/fomoofficer-backend/backend/tests/`:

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

**4failed,2539passed,332warnings,60.42s,exit1**, no skips in this slice. All four failures are the existing `test_complete_current_position_source_recovers_score_free_meaning_with_an_unrelated_plan` combinations: two drafts × repeated/nonrepeated trace. They stop at line208 because actual reason`current_plan_source_resolved` differs from expected `coach_score_condition_source_recovered` or`None`.

The independent reconstructed controller probe then checked the remaining existing content conditions: rejected draft absent, no saved scorefilter present, daily planning+10EUR present, no invented90–100. All are true for both drafts. Thus those four assertion failures are route/reason compatibility failures, **not** four false content claims. They nevertheless leave the original test gate red and require deliberate reconciliation or restoration, not silent removal/waiver. P2-C is the separately observed missing requested decision, which the existing assertions do not cover.

## Confirmed Repairs and Limits

- Prior7889 strong-prior/current wrong-child variant now yields visible conflict and no fresh bot certificate, as described in A's control.
- New complete-cover/subset membership/absence and duplicate/stable-identity regressions pass in the existing plan-resolution module. The old different filtered parent cannot silently prove unique firstcheck in those tests. A concerns authoritative absence against direct reads when only one current inventory exists.
- Exact prior04e component-currentness answer was reprocessed from immutable artifact `/tmp/cfo-score-band-quality-04e2e3f2e.json`, using its actual question/tool trace and an explicitly reconstructed empty-target factual contract. `score_snapshot_claims_supported(original, rows)` isFalse. Controller completed a bounded factual SOL/EUR50 snapshot summary with actual oldest05:14:18CET; the unsupported all-three-current claim was discarded. This is a diagnostic controller replay, not provider or persisted-state acceptance.
- Existing new negative/currentness question/separate-quote controls pass. Numeric score/instrument/source clocks remain checked; no freshness-policy expansion is inferred.
- Style continuation proof uses the existing complete affirmative request grammar; added unknown correction/action negatives and positive style helper tests pass. Primary active-plan portfolio reads now request the owner-wide portfolio without relying on personal_context_reads; existing true/false flag variants pass. Neither passing helper/selector tests nor this report attests the new real continuation's stored focus/cursor or fresh provider output.
- Quoted stored-string source-clock protection is unchanged from the independently checked04e fix. No literal test/assertion/public39/78/rubric/threshold changes were made by QA.

All additional reproductions used existing public synthetic fixtures and project-vendored imports, inline Python only. No shared DB/API/provider calls or test/source file edits occurred. Source review results on earlier pins and the immutable04e75/78 provider report remain separate and unchanged.

Terminal scoped verdict: **NOT_ACCEPTED_SOURCE**. Three concrete repairs plus the explicit red test-contract reconciliation are required before claiming this source clear; fresh full backend/provider/worker and later official live gates remain independent work.
