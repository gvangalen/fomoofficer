# Independent local source QA: 68efb527a

Verdict: **NOT_ACCEPTED_SOURCE**. Two P2 correctness gaps remain. This is local source QA, not provider, production, full-runtime or release acceptance.

Reviewed exact clean HEAD `68efb527a069844b9e0623a855557f52ab43fdbf`, branch `codex/cfo-plan-score-band-proof-20261219`, against main baseline `1a7b4ce0a665c3ada91a1b00e663030dc5adce4e` in the owned cfo-score-freshness worktree. Read canonical QA/process/status, active score-band goal and prior terminal handoff. No product/test files changed; no provider/network, protected fixture or production access used.

## Findings

### P2 A: Disjunction is interpreted as interval intersection

`backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:408-423` collects all lower and upper predicates in a clause, then unconditionally combines `max(lows)` and `min(highs)`. It does not prove that the relationship is conjunctive. Thus:

> De score is minstens 61 of maximaal 75, dan valt die binnen je zone.

is accepted for a saved inclusive 61-75 interval. The asserted OR condition admits scores below 61 and above 75, not just 61-75. This is not merely an unrecognized synonym: both recognized predicates are parsed, but their Boolean relationship is changed. The pure guard returns `None`; the full `_minimal_read_answer` also returns `completed`, `reason=None`, and the entire erroneous draft unchanged for AAPL/USD, SOL/EUR and SPY/USD.

Expected: evaluate each sufficient alternative independently, or refuse a condition whose connective structure is not established. Do not silently intersect OR alternatives. Add controller-level negatives retaining the coherent surrounding answer and valid next check.

### P2 B: Printing the correct interval suppresses current-fit verification

Same file, `:428-444`: current-score consistency is checked only when `conditions` is empty. A range printed in a current-fit assertion populates `conditions`, preventing comparison against the verified current score. Thus:

> De gelezen score voldoet aan de opgeslagen scorezone 61-75.

(reproduced with the actual en-dash spelling `61–75`) is accepted despite current verified score 36.7. The pure guard returns `None`; full controller preserves this contradiction unchanged for AAPL/USD, SOL/EUR and SPY/USD. A correct earlier statement that 36.7 is below 61 does not erase the later false affirmative fit statement.

Expected: distinguish a hypothetical interval rule from a current-fit assertion. Validate the latter against the verified current score even when the same clause names the complete correct saved interval. Preserve valid hypothetical and explicitly negative current-fit statements.

## Exact reproducible controller probe

Use the existing public test module, without changing its helpers or invoking provider/DB paths:

```python
from backend.tests.test_cfo_saved_score_condition import answer_for, range_rows

question = 'En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.'
claims = [
    'De score is minstens 61 of maximaal 75, dan valt die binnen je zone.',
    'De gelezen score voldoet aan de opgeslagen scorezone 61–75.',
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
        result = answer_for(draft, range_rows(asset, quote, market), question)
        print(asset, result.status, result.reason, result.text == draft)
```

Observed six lines: each asset twice, `completed None True`. Sources contain one exact current setup 9 / Eigen plan, exact linked strategy and current score 36.7, saved lower61/upper75, and matching active instrument. `coach.selected_setup_id` is not supplied. No owner/parent/market/date guard is bypassed or monkeypatched. `saved_score_condition_claim_gap` returns `None` for each corresponding complete draft with Decimal bounds/current score.

The surrounding correct score, name and concrete next check are material to this reproduction. A bare one-sentence unsafe draft can instead be overwritten by the pre-existing completeness recovery; testing only such drafts would miss both retained controller failures.

## Checks performed

- Read all changed product code, new test module, matrix and harness changes. Reviewed final minimal integration, source coverage reuse, prior owner/conversation-bound rejection-only path, typed recovery subject proof, one-sided renderer and clarification return shape.
- Ran the new module independently: **58 passed**, 104 existing warnings, 1.79s.
- Ran four-module local slice with `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`: `test_finn_coach_evidence_plan.py`, `test_cfo_coach_fact_boundaries.py`, `test_cfo_coach_quality_matrix.py`, `test_cfo_saved_score_condition.py`: **339 passed**, 103 warnings, 7.07s. This includes the new 58, not 397 distinct tests.
- Ran six additional in-memory full-controller probes above and pure guard probes covering conjunction/disjunction, multiple eligibility predicates, negative current fit and ordinary threshold wording. Observed the two retained failure classes; several other unsafe drafts correctly recovered.
- Independently compared JSON to baseline: all original 34 journeys /64 turns are structurally identical, rubric/axes/minimum/hard-failure settings unchanged; new total39 journeys /75 turns. Source description changed only as declared. Harness now derives stock/ETF classification from catalog and parameterizes saved bounds; no observed threshold/case removal.
- Existing new-module checks cover named/foreign/excluded subjects, ambiguous parents, absent current score, verified quoted labels, ordinary profile/cash facts, no-filter, one-sided conditions, inclusive endpoints, strict empty intervals and prior-context rejection without current advice. These pass, but do not cover the two complete-answer gaps above.

## Limits

No full backend, worker action matrix, real-provider75, live browser, authentication, SSE, storage/cursor persistence or protected workflows run by this review. A local `FinnResponsesVerifiedAnswer` return is not proof of actual persisted clarification/cursor metadata or dispatched owner isolation. Owner/source/time/selector boundaries were inspected and exercised only through the stated local tests/probes, not universally proven. Build's separate496-test claim is not substituted for independently measured339 tests. Prior terminal live NOT_ACCEPTED and earlier failed evidence remain unchanged.

No additional scoped harness blocker found. The two P2s above require correction and fresh validation before source clearance.
