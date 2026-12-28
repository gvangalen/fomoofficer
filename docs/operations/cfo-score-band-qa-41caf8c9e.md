# Independent local source QA: 41caf8c9e

Verdict: **NOT_ACCEPTED_SOURCE**. One P2 remains: a hypothetical point-value fit predicate can still waive a separate false current-fit assertion. Earlier exact negative-range and hypothetical-range probes are fixed.

Reviewed exact clean HEAD `41caf8c9e7b4bdd935bdd523827a24d222474d6c` in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`, full batch versus deployed baseline `1a7b4ce0a665c3ada91a1b00e663030dc5adce4e` and corrective delta from `2a441aeba050dfe2f05f051294300bc86a9fa25c`. Read active goal and retained prior source/live findings. No product/test changes, provider calls, API/worker access, protected fixtures or production operations.

## P2: Point conditions skip the compound-predicate proof

`backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:466-501`: the new compound check at494-499 is nested under `if comparisons or ranges`. A hypothetical equality such as `Als de score 70 is` is parsed later as a point, not a comparator or range, and never reaches this check. The clause-wide conditional flag then exempts a second current-fit assertion from current-score verification.

Exact false compound claim:

> Als de score 70 is, voldoet hij aan de koopzone en de huidige score voldoet ook.

Evidence: saved inclusive61-75, current36.7. The first predicate is correct; the separate claim that the current score also fits is false. The pure helper returns `None`. With the complete draft below, `_minimal_read_answer` returns **completed / reason=None / text exactly unchanged** for AAPL/USD, SOL/EUR and SPY/USD.

This is the same semantic family as the retained 2a441 compound finding, not a new unrecognized fit synonym. All relevant words and the hypothetical point are recognized; their proof obligation is bypassed because the numeric representation is a point instead of an interval.

Expected: independently verify each fit predicate's temporal and conditional scope regardless of whether its antecedent is a point, interval, comparator or nonnumeric condition. Refuse an unproved compound structure rather than letting one hypothetical antecedent authorize a different current claim. The ordinary resolver/clarification path can remain in control; no broader recovery authority is needed.

## Exact Controller Reproduction

Run with the verified venv and `PYTHONPATH=backend/fomoofficer-backend`, using existing public helper functions unchanged:

```python
from decimal import Decimal
from backend.tests.test_cfo_saved_score_condition import answer_for, range_rows
from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_claim_gap

question = 'Leg mijn opgeslagen plan uit. Lees alleen.'
claim = 'Als de score 70 is, voldoet hij aan de koopzone en de huidige score voldoet ook.'
print(saved_score_condition_claim_gap(
    claim, lower=Decimal(61), upper=Decimal(75), current_score=Decimal('36.7')))
for asset, quote, market in [('AAPL', 'USD', None), ('SOL', 'EUR', 1), ('SPY', 'USD', None)]:
    draft = (
        f'Voor je opgeslagen plan Eigen plan ({asset}/{quote}) is de laatst beschikbare '
        'benchmarkscore 36,7; die ligt onder je opgeslagen ondergrens van 61. '
        + claim +
        ' Controleer bij de volgende scoremeting of de score onder de ondergrens van 61 '
        'blijft en bekijk de volledige band 61–75.'
    )
    result = answer_for(draft, range_rows(asset, quote, market), question)
    print(asset, result.status, result.reason, result.text == draft)
```

Actual output:

```text
None
AAPL completed None True
SOL completed None True
SPY completed None True
```

The helper supplies a resolved exact current setup9/Eigen plan, linked strategy, matching current instrument and current score36.7, with no `coach.selected_setup_id`. No guard is patched, waived or bypassed by the probe. The answer's correct preceding current-score sentence and concrete next check are intentionally retained. This proves an unchanged local controller result, not a provider-frequency or live-runtime claim.

## Earlier Findings Retested

Across all three assets using the same full ordinary-plan draft:

- `Bij score 61–75 valt die niet binnen je opgeslagen scorezone.` now produces `clarification_required / score_condition_negative_interval_conflict`; bad draft not delivered.
- `Als de score tussen 61 en 75 ligt, voldoet hij aan de koopzone en de huidige score voldoet ook.` now produces `clarification_required / score_condition_compound_predicates_unverified`; bad draft not delivered.
- The new point-valued variant above remains unchanged. Thus the original exact regression closes, but the general predicate-binding issue does not.

Passing regression slice also retains earlier OR/current-fit fixes, named/excluded/foreign parent boundaries, one-sided/no-filter conditions, necessary checks, ordinary numeric profile/cash facts and current-only typed projection under verified whole-question scope. No additional recovery/owner/selector authority was added by this corrective delta.

## Source And Harness Review

- Reviewed full changed product/harness/tests versus main and incremental source parsing changes. Clause-local negative range overlap now includes inclusive endpoints; compound range check fails closed as intended for its covered shapes.
- Independently exercised `nagaan of`, the bounded `controleer ... of ... en of ...` form, source-clock22:01 and `voldoet dus niet`: no false interval gap on the declared source examples. An unsafe buy implication followed by a check still returns an interval conflict.
- Checked observational fullmatch exception: it covers a complete check form, not arbitrary trailing buy claims. Existing tests retain such negative cases.
- Relative-time fixture repair in `test_cfo_plan_source_reason.py` preserves current no-proposal behavior and adds explicit48-hour stale behavior. It does not remove stale protection or relax the production policy.
- Independently deep-compared matrix JSON: original34 journeys/64 turns unchanged; rubric/axes/minimum/hard-failure settings unchanged; total39 journeys/75 turns. Reviewed new below/inside/above fixture rotation and catalog-driven ETF classification. No additional harness blocker found.

## Validation Actually Run

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with these modules:

- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_cfo_coach_quality_matrix.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_plan_source_reason.py`

Result: **581 passed**, 103 warnings, 10.77s. No failures or skips in this slice. Build's636/644 development checks and full backend are separate evidence, not claimed as independently rerun. Additional pure/controller probes above were in-memory and made no product or fixture writes.

## Limits

This is local source/controller QA, not release acceptance. No full backend, provider75, worker action matrix, HTTP/SSE, live browser, auth, protected fixture or persisted cursor/clarification attestation. The other worktree's running2a441 provider evidence was not reviewed or altered. A safe typed projection for the narrow current-condition template does not prove the ordinary model-led plan path; the finding explicitly reproduces on that latter path. Prior failed source/live verdicts remain unchanged. No further scoped blocker established beyond the P2 above.
