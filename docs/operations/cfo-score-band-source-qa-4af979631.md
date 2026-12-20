# Independent LOCAL source QA: 4af979631

Terminal verdict: **NOT_ACCEPTED_SOURCE**. Remaining request-identity problems are independently reproduced, and an existing renderer regression is red. Earlier696 findings remain retained; their three exact examples are fixed, but the wider identity boundary is not cleared.

Reviewed exact clean HEAD `4af979631` (full revision verified in Git) in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`, complete corrective product/test diff from `696881f078efaef9d77cbaecb5a50744775c8b42`. No product/test edits, provider/API calls, database/business fixtures, protected material or production operations. Public fixture objects and controller calls were in-memory only.

## P2 A: Unknown corrective subjects still survive the residual-language filter

`backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:1637-1699` now refuses the reported `genaamd`, quoted and `Ik bedoel` examples. However, the actual proof still masks a generic plan pointer and checks only selected remaining nouns/negators/naming phrases. It does not positively consume the complete corrective referent.

Exact additional controller probes:

1. `Wat zou jij doen met mijn SOL/EUR-plan? Het heet Groei. Lees alleen.`
2. `Wat zou jij doen met mijn SOL/EUR-plan, wat ik Groei noem? Lees alleen.`
3. `Wat zou jij doen met mijn SOL/EUR-plan? Gebruik daarvoor Groei. Lees alleen.`

Existing public `current_rows()` has only setup9/Eigen plan and Eigen strategie; Groei is not owned/read. For each, `ordinary_coach_recovery_subject` returns setup9. With the same retained unsafe score draft as the existing ordinary-recovery tests, full `_minimal_read_answer` returns **completed / coach_score_condition_source_recovered**, names **Eigen plan** and gives its90-100/current50 advice. The requested unknown referent is not resolved, acknowledged or clarified.

The three exact696 examples (`..., genaamd Groei`, `..., “Groei”`, `Ik bedoel Groei`) now return proofNone and `clarification_required / score_condition_interval_conflict`; bad draft is not delivered. That confirms the narrow repair, not clearance for arbitrary naming corrections. The new cases are the same already-reported semantic class, not a request for a new advisory feature.

Expected: affirmative complete subject/reference proof (or a real resolver result for every additional referent) before canonical advice recovery. Unconsumed name/instruction/correction text must not become authority merely because none of the enumerated marker phrases matches. Do not repair only by adding `heet` or the sample name to another list.

Reproduce without source/test edits:

```python
from types import SimpleNamespace
from backend.tests.test_cfo_ordinary_source_recovery import current_rows, contract
from backend.services.finn_v2_coach_evidence_plan import ordinary_coach_recovery_subject
from backend.services.finn_v2_run_service import _minimal_read_answer

q = 'Wat zou jij doen met mijn SOL/EUR-plan? Het heet Groei. Lees alleen.'
rows = current_rows()
c = contract(q)
proof = ordinary_coach_recovery_subject(q, c, tuple(rows))
prepared = SimpleNamespace(response=SimpleNamespace(
    text='Bij score 50 of hoger valt je score binnen de opgeslagen band 90–100.',
    tool_trace=({'result': {'results': rows}},), uses_previous_response=False,
    turn_contract=c), previous_response=None, locale='nl', proposal_analysis=None)
r = _minimal_read_answer(message=q, prepared=prepared, user_time_zone='Europe/Amsterdam')
print(proof[0] if proof else None, r.status, r.reason, 'Eigen plan' in r.text)
```

Observed for all three variants: `9 completed coach_score_condition_source_recovered True`. Current source/entity/numeric facts are correct for Eigen plan, but that is not proof of the requested identity. No stale/foreign source or post-verifier waiver is supplied.

## P2 B: Existing unknown-bot-name renderer regression is red

Existing unchanged test `test_finn_coach_evidence_plan.py::test_typed_recovery_waits_below_band_and_distinguishes_paused_paper_position_from_fill` fails at line1943. Exact failing question:

> Mijn plan en bot. OnbekendeNaam, waarom niet die andere scoreband? Lees alleen.

Expected `render_coach_source_fallback(...) is None`; actual renderer returns source-bound AAPL90-100/current50 wait advice for the available bot. New generic coordinated plan/bot recognition in `_bot_row` accepts a punctuation boundary and ignores the unknown name after it. This is an actual existing regression assertion, not a new test written by QA.

Independent isolated rerun remains red:1failed,103warnings,0.99s. The broad six-file slice also catches the same failure. This renderer-level route is separate from findingA's new ordinary subject proof; both must respect the same unknown-name boundary. No full provider-delivery claim is made from the renderer assertion alone.

## P2 C: Name uniqueness uses a different normalization from name recognition

Same evidence-plan file `:1714-1731`: the question/source-label matcher is case-insensitive, while `matching_ids` uses exact `row['name'] == name` (and exact child names). Existing entity resolver `_normalized_name` uses casefold plus whitespace collapse. Thus a source name can match the question but be excluded from uniqueness analysis because of casing/spacing.

Independent proof probe:

```python
q = 'Wat zou jij doen met mijn SOL-plan? Ik bedoel Eigen plan. Lees alleen.'
rows = current_rows()
inv = next(r['data'] for r in rows if r['scope'] == 'read_saved_setup_inventory')
inv['quote_currency_filter'] = None
inv['setups'].append(dict(inv['setups'][0], setup_id=10, name='EIGEN PLAN',
    pair='SOL/USDT', quote_currency='USDT', market_id=2))
inv['setup_count'] = 2
proof = ordinary_coach_recovery_subject(q, contract(q), tuple(rows))
```

Observed: proof9, despite two normalized-equivalent labels across EUR/USDT and no requested quote. `Eigen  plan` gives the same wrong uniqueness proof. Exact duplicate `Eigen plan` correctly givesNone. Expected same canonical label equivalence for matching AND uniqueness before a case-insensitive textual reference becomes one parent identity.

Limit: full `_minimal_read_answer` in this synthetic setup returns an existing current-position-parent answer with reasonNone even for the exact-duplicate control; I do not attribute that route to this new proof or claim the proof difference alone caused those controller results. This finding is a demonstrated contract error in the new uniqueness predicate, independently of that other route. The source guard is meant to certify uniqueness and must not certify this ambiguous label.

## Other Corrective Delta Reviewed

- FrontDoor preserves ReadExecutor's proved position parent when model answer mode says collection; conflicts are explicitly unavailable. Parent-drift metadata is downgraded and focused turn_request is not emitted after parent change.
- Shared position proof can now recover the actual linked score-free plan with multiple unrelated plans, and the selected parent binds one matching linked Paper bot/strategy under strict IDs and current instrument checks.
- Missing/ambiguous/Live/unbound/duplicate sources remain rejected in passing existing tests. No new owner/action authority observed.
- No-explicit-pair ordinary recovery now requires unfiltered quote inventory. Existing quote-filter and two-quote tests pass. FindingC shows the remaining label-normalization gap, not removal of that inventory requirement.
- No-filter typed text reuses common saved cadence/amount facts; selected explanation avoids repeating those facts. The helper extraction is source-scoped and does not invent price-level currency or historical fill joins.
- Existing source/entity/profile/price/cost/turn checks remain in recovery. Their correctness for a selected entity cannot substitute for proving the user's requested entity, as findingA demonstrates.
- Earlier measurement-basis UTC and contextual-component currentness guard fixes remain unchanged from696. No fresh provider acceptance is inferred from old successful diagnostic replays.

## Validation Actually Run

Verified venv `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_position_plan_parent.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_score_temporality.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`

Result: **922passed /1failed**,104warnings,16.67s, exit1. Same failing existing test independently rerun in isolation and still failed; not counted as another distinct case. Build's474/2513 results are separate earlier slices, not independent final evidence here. No assertions, tests or product files changed.

Additional in-memory checks: six old/new unknown-reference controller forms, complete inventory duplicate-name proofs including case/space variants, with explicit controls. No provider, API or SQL call.

## Limits

Local source/controller/renderer assessment only. No full backend, fresh provider78 content review, worker action matrix, HTTP/SSE, live browser, auth/protected fixtures or independent persisted cursor/clarification audit. The separate in-progress4af provider run is not reviewed here. Old696 source NOT_ACCEPTED and old378 content68/78 remain unchanged; later source changes cannot retroactively accept them. Fresh applicable gates remain mandatory after correction, including the red existing regression.
