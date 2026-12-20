# Independent local source QA: 93e9bdb91

Verdict: **NOT_ACCEPTED_SOURCE**. The retained41caf point-compound failure is fixed. One P2 remains: an accepted numeric sufficiency question loses its requested value and is answered as current measured-score membership instead.

Exact reviewed clean HEAD `93e9bdb91dcfa8d8cc9a9bd51e991d6165b78058` in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. Reviewed full product/harness/test batch versus deployed baseline `1a7b4ce0a665c3ada91a1b00e663030dc5adce4e` and incremental delta from41caf. Read active goal/status and retained prior source/live findings. No product/test edits, provider calls, fixture writes, local API/worker reads, protected data or production operations.

## P2: Numeric request value is discarded by the admitted question form

`backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:653-663` explicitly accepts `is ... score [bij/vanaf/minstens] N [of hoger] genoeg/voldoende voor ...`. That form does not capture N or its operator, and returns `SavedScoreConditionQuestion(hypothetical_score=None)`. Only the separate `Als ... N is/wordt ...` form preserves a point. The caller therefore projects current measured membership for a different question.

Exact owner-bound setup61-75, current70:

> Is de score 76 genoeg voor mijn opgeslagen plan? Lees alleen.

Observed proof: `SavedScoreConditionQuestion(hypothetical_score=None)`.

Full controller result: `completed / saved_score_condition_projected` with:

```text
Je opgeslagen AAPL/USD-plan vraagt een benchmarkscore van 61–75. De gelezen score is 70, dus binnen die band: de scorevoorwaarde is wel vervuld.
- Plan: opgeslagen setup ‘Eigen plan’, scoreband 61–75; gekoppelde strategie ‘Eigen strategie’.
- Benchmarkscore voor AAPL/USD: 70 volgens de gelezen scorebron; oudste indicatorbron 2026-12-18 00:59:59 CET.
Volgende controle: toets bij de volgende beoordeling opnieuw of de AAPL/USD-benchmark binnen 61–75 valt, samen met de overige voorwaarden van deze setup.
```

The requested76 is not mentioned or assessed, and there is no refusal or clarification. The same happens for `Is de score bij 76 genoeg ...`. Conversely, current36.7 plus `Is de score 70 genoeg ...` yields a current-score failure/wait explanation, never assesses the asked70. Explicit pair forms reproduce on AAPL/USD, SOL/EUR and SPY/USD: with current70, asked60 and76 each return completed/current-condition-fulfilled and omit the requested value; asked70 follows the same current route. Source measurement remains correctly labelled70; this finding is **not** a fabricated measurement or pair substitution. It is an admitted question answered on the wrong numeric referent, materially ambiguous for a saved buy condition.

Expected: preserve the requested point/comparator semantics before taking over the answer. An equality-point question should assess that point separately from the measured score; `vanaf/minstens/of hoger` asks about a sufficient interval, not necessarily a single point. If a form cannot be proved, leave it to the ordinary resolver or clarify rather than silently treating it as a current-score question. Do not copy the requested value into measured evidence.

## Exact Reproduction

Use the existing public test helpers unchanged, with the verified venv and `PYTHONPATH=backend/fomoofficer-backend`:

```python
from backend.tests.test_cfo_saved_score_condition import answer_for, range_rows
from backend.services.finn_v2_coach_evidence_plan import saved_score_condition_question

contract = {'targets': [{'setup_id': 9, 'name': 'Eigen plan'}]}
for asset, quote, market in [('AAPL', 'USD', None), ('SOL', 'EUR', 1), ('SPY', 'USD', None)]:
    rows = range_rows(asset, quote, market, score=70)
    for point in (60, 70, 76):
        q = f'Is de {asset}/{quote}-score {point} genoeg voor mijn opgeslagen plan? Lees alleen.'
        print(saved_score_condition_question(q, contract, tuple(rows)))
        result = answer_for('Draft', rows, q)
        print(asset, point, result.status, result.reason,
              str(point) in result.text,
              'scorevoorwaarde is wel vervuld' in result.text)
```

Every proof returns `hypothetical_score=None`. Every controller result is `completed / saved_score_condition_projected`; fulfilled=True for all points. Asked60/76 are absent;70 is present because it is the current measurement. Sources have exact completed setup9/Eigen plan, linked strategy, matching current instrument and source70. No selected-setup recovery flag or guard waiver is supplied. No provider, database or production assumptions are needed.

## Prior Blockers And New Boundaries Retested

- Exact41caf unsafe compound `Als de score 70 is, voldoet hij aan de koopzone en de huidige score voldoet ook.` now returns `score_condition_compound_predicates_unverified` and full controller clarifies on the ordinary plan question for AAPL/SOL/SPY. Bad draft is not preserved.
- Earlier negative-range and comparator/current-fit regressions remain in the passing source slice.
- Numeric no-filter observational checks now reject before observational exemption. Existing ordinary cash/profile checks and legitimate measured inequalities remain in the passing slice.
- Explicit `Als ... later N is ...` point questions retain their ephemeral request value, inclusive endpoints0/61/70/75/76/100 and labelled current36.7 in the passing tests. This fixes that specific grammar; it does not fix the separately admitted `Is ... N genoeg ...` form above.
- Independently probed `requested_score_pair_supported`: explicit hypothetical76 alone passes, but appending `De huidige AAPL/USD-benchmarkscore is 76.` fails. A one-sided inspection limit61 alone passes, but appending a current measured61 assertion fails. Thus no later measured-score waiver was demonstrated by the new per-number exemptions.
- Reviewed full-request foreign/excluded/extra-subject rejection, exact setup/strategy/pair source checks, no-filter and one-sided rendering, current-versus-prior evidence and existing post-verifier chain. No additional scoped owner/pair/cursor authority blocker established. These are bounded source/test observations, not end-to-end attestation.
- Matrix/harness retain the original64 cases and unchanged rubric, with39 journeys/75 turns as previously checked; no threshold/case removal or production claim introduced by this delta.

## Validation Actually Run

Five-module local slice:

- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_cfo_coach_quality_matrix.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_plan_source_reason.py`

`/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`: **625 passed**, 103 warnings, 12.23s.

Additional source-verifier slice:

- `test_finn_v2_source_moment_claims.py`
- `test_finn_v2_source_moment_partial.py`

Same command: **84 passed**, 103 warnings, 2.71s.

Total independently executed: **709 distinct tests passed**. Build's958-test development result remains separate, not asserted as independently rerun. Additional in-memory controller/proof/source-verifier probes were read-only and did not modify test files.

## Limits

Local source/controller QA only. No full backend, real-provider75, worker actions, HTTP/SSE, live browser, authentication, protected fixture, persisted cursor/clarification or DB-independent storage proof. Old2a441 provider75 results were not treated as this source's gate. Actual point/equality versus sufficient-interval request semantics remain the P2 above; no claim that the source verifier fabricated current data. Earlier NOT_ACCEPTED_SOURCE and terminal live verdicts remain unchanged. No further scoped blocker established in this review.
