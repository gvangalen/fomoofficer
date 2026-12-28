# Independent local source QA — bcdde955a

## Verdict and Pin

**NOT_ACCEPTED_SOURCE** — one remaining P2 family: an exempt first relation suppresses a second restrictive acquisition claim in the same sentence. Four complete-controller counterexamples cover two distinct exemption branches. The five original015counterexamples are now rejected.

Exact clean commit `bcdde955aa3c8408f5904c4a2fe0a27ffcd51148`, branch `codex/cfo-execution-size-scope-20261220`, `/Users/gvangalen/.codex/worktrees/cfo-execution-size-scope/fomoofficer`. Reviewed the complete runtime/test delta from015e2549c480e097ce869677c74006dc124ce39d. The only runtime change is the shared execution-size scope helper; controller/action/storage selection authority is unchanged. Read current status and retained source/content reports. No changing worktree was followed.

Read-only QA: no product/test/assertion/rubric/public matrix edits, provider/API/DB/shared-runtime operations, protected fixtures or production access. Only this report was written. Worktree remained clean after testing. No provider/persistence/worker/release acceptance is inferred from this source review.

## P2 — Exceptions Authorize an Entire Sentence Instead of Only Their Own Claim

Location: `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:1963`–1986, particularly denial exemption1976–1977 and specific-size exemption1985–1986.

The new bounded relation logic finds only the **first** acquisition expression in a punctuation-delimited sentence. If a denial or a valid numeric comparison applies, it `continue`s the entire sentence. Another acquisition restriction later in that sentence is never checked. This is not a request for arbitrary natural-language completeness: the remaining prohibited acquisitions and restriction words are already recognized by the new expressions, but whole-sentence exemption prevents their validation.

### A. Denial of One Inference Hides a Second Positive Ban

Both independently delivered unchanged:

1. `Het vaste bedrag is €10. Dit betekent niet dat extra aankopen verboden zijn en iedere extra aankoop is daarom verboden.`
2. `Het vaste bedrag is €10. Een extra aankoop is geen afwijking van die regel en elke verdere aankoop is verboden.`

The initial denial is legitimate. It does not negate or support the coordinated positive prohibition. The current anti-adversative check lists `maar/toch/echter/but/however` and selected `en/and + subject` tokens, so `en iedere`/`en elke` receives the blanket denial exemption.

Actual helper returns`None`; complete `_minimal_read_answer` returns **completed**, reason`None`, the entire draft unchanged, for each case. This reproduces a financial-rule assertion not proved by the per-execution size10.

Required boundary: bind negation/denial to its own predicate and inspect every additional acquisition assertion. A different noun subject after coordination must not inherit that denial. An absence-of-adversative-token test is not a complete relation proof.

### B. Valid Numeric Comparison Hides a Trailing Ban

Both independently delivered unchanged:

3. `Het vaste bedrag is €10. Een extra aankoop van €15 wijkt af van het vaste bedrag van €10 per uitvoering, daarom is elke extra aankoop verboden.`
4. `Het vaste bedrag is €10. Een extra aankoop van €10 is gelijk aan het vaste bedrag van €10 per uitvoering, daarom is elke extra aankoop verboden.`

The first numerical comparisons are correct for a unique source execution size10:15differs and10equals. Neither comparison proves that **every** extra acquisition is forbidden. `re.match(predicate + fixed.pattern, relation)` consumes only the initial comparison prefix and then exempts the entire sentence, including its unsupported second proposition. The equal-size example shows that this is not merely the already-fixed false `10differsfrom10` case.

Actual helper returns`None`; complete controller **completed**, reason`None`, whole draft unchanged, for both cases. The15case is actually accepted by the controller with the same original question; it is not reported merely as a pure-helper gap or a hypothetical acceptance assumption.

Required boundary: a valid per-execution comparison only authorizes the comparison's complete bounded proposition. A restrictive remainder must be independently proved or rejected/source-recovered. Do not silently ignore unconsumed causal text or another acquisition predicate. Keep genuine numeric comparison statements and supported independent plan conditions intact.

## Shared Executable Reproduction

All nine retained/new variants below were executed through the same actual minimal controller, with existing public synthetic fixtures:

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
draft = ('Het vaste bedrag is €10. Een extra aankoop van €10 is gelijk aan '
         'het vaste bedrag van €10 per uitvoering, daarom is elke extra aankoop verboden.')
p = SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
    response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': rows}},),
        uses_previous_response=False, turn_contract=dict(question=q, targets=[])))
gap = fixed_execution_amount_scope_gap(draft, rows)
answer = _minimal_read_answer(message=q, prepared=p, user_time_zone='Europe/Amsterdam')
print(gap, answer.status, answer.reason, answer.text == draft)
```

Actual for each new four: `None completed None True`. Source execution_modefixed/base_amount10 establishes amount per execution only, not a categorical total/frequency ban. There is no separate current source for the claimed prohibition. A score condition may independently support waiting, but it does not make these causal fixed-amount-rule inferences true.

These are reconstructed synthetic controller inputs, not new real-provider calls or persisted-state exports. The previous actual provider artifacts remain unchanged and are not retroactively failed on variants they did not deliver.

## Confirmed Closures and Controls

Repeated all five original015probes end to end on this exactpin:

| Original draft | Actual result |
| --- | --- |
| Het vaste bedrag is €10 per uitvoering. Je kunt daarom geen extra aankoop doen. | Guard gap; clarification_required/fixed_amount_scope_unverified; draft discarded. |
| Het vaste bedrag is €10 per uitvoering. Je mag daarom niet nog eens bijkopen. | Same bounded rejection/clarification. |
| Het vaste bedrag is €10 per uitvoering. Daarom is elke extra aankoop verboden. | Same bounded rejection/clarification. |
| Vanwege het vaste bedrag van €10 per uitvoering mag je geen extra aankoop doen. | Same bounded rejection/clarification. |
| The fixed execution amount is €10. Therefore you may not make an additional purchase. | Same bounded rejection/clarification. |

Committed positive controls for ordinary per-execution description, explicit denial, independently described score/calendar condition, plain nonrestrictive order description, and genuine numeric comparisons pass in the independent slice. The new false equal-size and `maar`compound-denial negatives pass too. The new findings concern different second-predicate boundaries: a recognized correct/negative first statement cannot license later positive prohibition in the same sentence.

No additional runtime code changes to owner/pair/parent/source-clock/cost/price/action/cursor boundaries occur in this delta. The existing original reason assertions and stronger requested-hold/reason/no-current-score-filter assertions remain passing. That source/test continuity does not attest a new runtime78or actual persisted focus.

## Independent Existing Test Slice

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`, twelve existing modules under `backend/fomoofficer-backend/backend/tests/`:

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

**2561passed,332warnings,60.28s,exit0**, no skips. This is the actual independent twelve-module run, not Build's2614/thirteen-module selection or a full backend repetition. Additional inline probes made no source/test file edits and did not add test cases.

Earlier015sourceNOT_ACCEPTED,6absourceNOT_ACCEPTED and6abALL78NOT_ACCEPTED_LOCAL77/78 remain unchanged. No original matrix/rubric/threshold/permission was removed or waived. No official live QA was started.

Terminal scoped verdict: **NOT_ACCEPTED_SOURCE** — one remaining semantic exemption family, two concrete branch mechanisms, four complete-controller counterexamples. Fix claim-local exemption boundaries rather than extending a connector/subject denylist; then re-run independent source and fresh runtime gates.
