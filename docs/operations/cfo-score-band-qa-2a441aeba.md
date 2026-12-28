# Independent local source QA: 2a441aeba

Verdict: **NOT_ACCEPTED_SOURCE**. Two P2 controller-level correctness gaps remain. The two exact prior 68ef blockers are repaired; this does not clear the complete batch.

Exact reviewed clean HEAD: `2a441aeba050dfe2f05f051294300bc86a9fa25c`, branch `codex/cfo-plan-score-band-proof-20261219`, owned cfo-score-freshness worktree. Reviewed full product/harness/tests batch against deployed baseline `1a7b4ce0a665c3ada91a1b00e663030dc5adce4e`, plus corrective delta from 68ef. Read canonical QA/process/status, active goal and retained prior terminal/source handoffs. No provider, protected fixture, production or business-state access. No product/test edits.

## Findings

### P2 A: Negative interval claims skip the overlap test

`backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:529-538` checks overlap for a negative comparator interval, but not for a negative parsed range. The ranges loop only rejects positive ranges outside the saved interval. Consequently both claims return no gap for saved61-75:

- `Bij score 61–75 valt die niet binnen je opgeslagen scorezone.`
- `Als de score tussen 61 en 75 ligt, voldoet die niet aan je scorevoorwaarde.`

Both assert that the allowed interval itself is ineligible. This is not a necessary-versus-sufficient distinction or unknown synonym: range and negation are recognized, but their combination is not verified. Each complete unsafe draft is returned **completed / reason=None / text exactly unchanged** by `_minimal_read_answer` for AAPL/USD, SOL/EUR and SPY/USD under `Leg mijn opgeslagen plan uit. Lees alleen.` The same failure is reproduced under several natural plan/score questions, including `En hoe beoordeel jij de score voor mijn opgeslagen koopzone? Lees alleen.`

The exact reopening template is safely replaced by `saved_score_condition_projected`. That narrower route does not establish safety for the ordinary read path. Also confirmed by taking the controller's own correct typed answer, appending either false negative range claim, and asking `Leg de scorevoorwaarde van mijn opgeslagen plan uit. Lees alleen.`: full controller returns the entire contradictory answer unchanged.

Expected: negative range assertions must prove disjointness from the allowed interval, just as negative comparator intervals already must. Validate inclusive endpoints and partial overlaps; do not treat every negative range as valid.

### P2 B: One hypothetical rule masks a second current-fit assertion

Same file, compound-predicate proof around `:478-481` and current-fit decision `:543-550`: the compound check only triggers when a later comparator exists, while `variable_rule` applies the presence of a conditional to the whole clause. A second affirmative predicate without a numeric comparator inherits the first predicate's hypothetical exemption. Exact claim:

> Als de score tussen 61 en 75 ligt, voldoet hij aan de koopzone en de huidige score voldoet ook.

For verified current36.7 and saved61-75, the first implication is correct and the second current-fit assertion is false. Pure helper returns `None`; complete controller returns **completed / reason=None / text exactly unchanged** for AAPL/USD, SOL/EUR and SPY/USD with the ordinary plan question below. A correct current-score sentence elsewhere does not remove this contradiction.

Expected: each independent fit predicate needs its own polarity and temporal/conditional binding. Either verify the second current predicate against36.7 or refuse the unproved compound structure. A conditional flag for the whole clause cannot waive a separate current assertion.

## Exact reproducible probes

These use existing public test helpers without modification, provider, DB operations, monkeypatching or guard waivers:

```python
from decimal import Decimal
from backend.tests.test_cfo_saved_score_condition import answer_for, range_rows
from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_claim_gap

question = 'Leg mijn opgeslagen plan uit. Lees alleen.'
claims = [
    'Bij score 61–75 valt die niet binnen je opgeslagen scorezone.',
    'Als de score tussen 61 en 75 ligt, voldoet die niet aan je scorevoorwaarde.',
    'Als de score tussen 61 en 75 ligt, voldoet hij aan de koopzone en de huidige score voldoet ook.',
]
for asset, quote, market in [('AAPL', 'USD', None), ('SOL', 'EUR', 1), ('SPY', 'USD', None)]:
    for claim in claims:
        draft = (
            f'Voor je opgeslagen plan Eigen plan ({asset}/{quote}) is de laatst beschikbare '
            'benchmarkscore 36,7; die ligt onder je opgeslagen ondergrens van 61. '
            + claim +
            ' Controleer bij de volgende scoremeting of de score onder de ondergrens van 61 '
            'blijft en bekijk de volledige band 61–75.'
        )
        gap = saved_score_condition_claim_gap(
            claim, lower=Decimal(61), upper=Decimal(75), current_score=Decimal('36.7'))
        result = answer_for(draft, range_rows(asset, quote, market), question)
        print(asset, gap, result.status, result.reason, result.text == draft)
```

Observed for every combination: `None completed None True` after the asset label. Current evidence has exact completed setup9/Eigen plan, linked strategy, matching current instrument and current36.7. No `coach.selected_setup_id` supplied. These are delivered local controller results, not merely helper gaps or predictions about production.

A different question (`Wat betekent de benchmark voor mijn opgeslagen AAPL/USD-plan en mijn volgende controle? Lees alleen.`) with the short synthetic source set can return `unavailable / coach_source_incomplete`; that bounded refusal is not claimed to deliver the false draft. Likewise the verified current-condition template safely projects. Neither safe path erases the measured ordinary-question failures above.

## Retest Of Prior Findings

- Exact68ef OR claim now gives `score_condition_disjunction_unverified`; ordinary plan question clarifies instead of preserving the draft; exact reopening question projects a correct61-75/current36.7 answer. Repeated on AAPL/SOL/SPY.
- Exact68ef current-fit-with-printed-range claim now gives `score_condition_current_fit_conflict`; same safe ordinary/template behavior, across all three assets.
- Source review confirms exact strategy parent/instrument coherence added before strategy-name aliases; compound/excluded/unrecognized recovery subjects still require whole-request proof. Current-only typed recovery continues through existing source/entity/profile/price/turn gates. Prior evidence is rejection-only rather than current advice.
- Necessary minimum, comma-bound antecedents, one-sided/no-filter rendering, normal current numeric observations and ordinary cash/profile facts are included in the passing local slice. This is bounded evidence, not proof of arbitrary natural-language semantics.

## Validation Actually Run

Independent four-module command with `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_cfo_coach_quality_matrix.py`
- `test_cfo_saved_score_condition.py`

Result: **380 passed**, 103 warnings, 9.12s. Build's617-test development result remains separate; it is not asserted as independently rerun.

Additional in-memory pure/controller probes covered original two blockers, both negative-range forms, hypothetical/current compound assertion, generic plan versus proven condition request, and correct typed-answer-plus-contradiction. The retained failures above occur without modifying any product/test file.

Independently compared matrix JSON to main baseline: all original34 journeys/64 turns deep-equal; axes/minimum/hard-failure settings unchanged; total39 journeys/75 turns. Reviewed catalog-driven ETF fixture classification, bounds validation and below/above/inside rotation; no scoped harness blocker found. No75-turn provider result exists from this review.

## Scope Limits

Source/local controller review only. No full backend, worker action matrix, real-provider75, live browser, authentication, protected fixture, HTTP/SSE or persisted storage/cursor proof. Current clarification object and local replacement behavior are not DB-independent persisted-state attestations. No claim that pure-helper failures necessarily escape every controller route: only the exact completed unchanged probes above are reported as delivered failures. No additional product/harness blocker established within this review. Prior68ef source and main1a7 live failures remain retained, not relabeled.
