# Independent local source QA: bba414924

Verdict: **NO_BLOCKER_SOURCE** within the reviewed source/local-controller scope. The retained93e9 numeric-referent P2 is closed in independently reproduced point and lower-interval questions. This is not provider, full-runtime, deployment or live acceptance.

Exact reviewed clean HEAD `bba414924bf94550ada3622b99c5af15aac78619`, worktree `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. Reviewed full product/harness/test batch versus deployed baseline `1a7b4ce0a665c3ada91a1b00e663030dc5adce4e` and corrective delta from93e9. Read active goal/status and retained prior source/live findings. No product/test changes, provider calls, local API/worker access, protected fixtures or production operations.

## Findings

No additional scoped blocker established. Earlier failed source reports and terminal live NOT_ACCEPTED remain retained; their old results are not retroactively cleared.

## Exact Prior Finding Retested

Existing public helpers from `test_cfo_saved_score_condition`, without modification or guard waivers, provide exact completed setup9/Eigen plan, linked strategy, matching current instrument and current70 for AAPL/USD, SOL/EUR and SPY/USD.

For `Is de [pair]-score N genoeg voor mijn opgeslagen plan? Lees alleen.` and the `bij N` variant:

- Tested N =0,60,61,70,75,76,100 on all three assets: **42 complete controller probes pass**.
- `saved_score_condition_question` now preserves the requested point, rather than returning an empty current-score request.
- Full controller is completed, explicitly labels the requested hypothetical value, computes inside only for61/70/75 in saved61-75, labels0/60/76/100 outside, and keeps the actual measured70 separate.
- Thus the previous asked76/current70 substitution is not delivered. The requested76 is evaluated and is not copied into measured evidence.

Example reproducible probe:

```python
from backend.tests.test_cfo_saved_score_condition import answer_for, range_rows
from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_question

rows = range_rows('AAPL', 'USD', None, score=70)
q = 'Is de AAPL/USD-score 76 genoeg voor mijn opgeslagen plan? Lees alleen.'
proof = saved_score_condition_question(
    q, {'targets': [{'setup_id': 9, 'name': 'Eigen plan'}]}, tuple(rows))
assert proof.hypothetical_score == 76
result = answer_for('Draft', rows, q)
assert result.status == 'completed'
assert 'hypothetische score van 76' in result.text
assert 'valt die buiten je opgeslagen scorezone' in result.text
assert 'geen nieuwe meting' in result.text
assert 'laatst gelezen benchmarkscore is 70' in result.text
```

## Interval Operators And Quantifiers

Independently ran **18 complete controller probes**, using `vanaf N`, `minstens N`, and `N of hoger`, across these saved conditions/scenarios:

| Saved interval | Requested lower interval | Entire requested interval sufficient |
| --- | --- | --- |
|61-75|61-100|No|
|61-75|76-100|No|
|61-no upper bound|61-100|Yes|
|61-no upper bound|60-100|No|
|No lower bound-40|0-100|No|
|0-100|0-100|Yes|

Each accepted request carries `hypothetical_minimum=N`, not a current measurement or equality point. Controller output contains the correct `Elke` or `Niet elke` quantifier, current70 separately and `geen nieuwe meting`.

Independently ran **64 pure quantifier probes**: allowed intervals0-100,61-75,61-no upper bound and no lower bound-40; requested minima0/40/60/61/70/75/76/100; positive and negative universal claims. Results match interval-subset truth in the0-100 domain. `Niet elke` correctly means not-all, not that every value is outside. In particular, it is false for a requested interval entirely included in the saved interval and true when at least one requested value lies outside.

## Scope And Measured-Source Boundaries

- Five additional admitted numeric-question variants with an unknown setup, foreign SOL/EUR plan, excluded current plan, buy action or portfolio comparison are refused by the narrow question proof. This does not claim exhaustive natural-language or owner isolation coverage.
- The ephemeral request point/minimum remains separate from completed evidence; the renderer rejects simultaneously supplied point/minimum parameters and invalid/non-finite values. Production evidence/owner/parent/pair verification remains in the existing chain.
- Independently checked `requested_score_pair_supported` on a minimum scenario: `Niet elke hypothetische score vanaf61...` passes as a scenario, but appending an asserted current AAPL/USD benchmark61 fails against actual36.7. Existing passing regression tests retain analogous equality-scenario and inspection-limit checks.
- Source review confirms new per-number hypothetical classification does not wholesale waive a sentence or later current assertion. No measured-score guard relaxation beyond recognizing the explicit scenario occurrence was observed in the reviewed delta.
- Prior compound/negative-range/current-fit/OR regressions, no-filter numeric checks, necessity versus sufficiency, named/foreign/excluded subjects, ordinary cash/profile values, source clocks and correct negation remain in the independently passing suite.
- Reviewed current-only projection and rejection-only previous-context use. No new read service, order path, authority or persisted request-value evidence added. Local verified-answer objects are not independently persisted cursor/clarification attestations.

## Harness And Public Matrix

Independently parsed baseline and current JSON and verified all original34 journeys/64 turns deep-equal and rubric/axes/minimum/hard-failure settings unchanged. Current matrix is39 journeys/78 turns, with three new numeric-point followups. Reviewed catalog-driven ETF fixture classification, bounds validation and below/inside/above variants. No scoped harness blocker found. No78-turn provider acceptance is implied by these source checks.

## Validation Actually Run

Verified venv: `/tmp/cfo-integrated-validation-venv/bin/python`.

Command: `python -m pytest -q --disable-warnings` on:

- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_cfo_coach_quality_matrix.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_plan_source_reason.py`
- `test_finn_v2_source_moment_claims.py`
- `test_finn_v2_source_moment_partial.py`

Independent result: **731 passed**, 103 warnings, 15.64s. Build's1075-test development result remains separate; it is not asserted as independently rerun. Additional in-memory probes:42 point controllers,18 interval controllers,64 pure quantifier checks, five negative scope checks and later wrong-measurement rejection. No test/product files changed.

## Limits And Residual Risk

Source/local controller clearance only. No full backend, real-provider78, worker action matrix, HTTP/SSE, live browser, auth, protected fixture or DB-independent storage/cursor proof. Old93e9 targeted provider11 and old2a441 provider75 are not this source's runtime gate. The language guard is explicitly bounded, not universal semantic proof; full provider/content review must still inspect every actual answer, including automatic passes and ordinary model-led plan questions. Current production/main identity was not retested or changed by this local assignment. Fresh runtime/worker/CI/deploy and separate immutable live handoff remain required.
