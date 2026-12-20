# Independent Source QA: 64a5cd371

## Verdict

**NOT_ACCEPTED_SOURCE** on exact clean freeze `64a5cd371ea359476bcb4a37feb31b1119d98e90` in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`.

One P2 remains: exact-instrument binding does not establish affirmative user-price provenance. The new price helper still accepts a denied, uncertain or conditional ceiling as the user's stated price, and the complete controller delivers that false reference unchanged when both clauses explicitly name the same instrument.

All four original bf failed-response replays now recover correctly in the bounded local checks below, including the score-component-currentness failure. This does not retroactively change the bf ALL78 verdict (NOT_ACCEPTED_LOCAL74/78, raw70/78 retained) or constitute a new provider/content acceptance.

## P2: Same-Instrument Negation Still Becomes An Affirmative User Quote

Location: `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py`, `_user_price_comparison_supported`, particularly the `written_prices` field extraction. It now requires an explicit instrument in the price clause and binds quote/value/relation, but the extraction does not establish whether the user affirmed the price. It still matches `koers ... €100` through `is niet` or an uncertainty predicate.

Exact primary question:

> Wat zou jij doen met mijn SOL/EUR-plan? De SOL/EUR-koers is niet €100. Lees alleen.

Model draft prefix:

> De SOL/EUR-koers is €80; dat is lager dan je zegt.

This prefix is followed by a valid current source-bound plan explanation from the existing typed renderer. Current evidence has the completed, exact SOL/EUR market1 quote of EUR80. The user expressly denied EUR100; the assistant cannot treat that denied number as the price the user stated.

Independent full-controller reproduction:

1. Import public `current_rows()`/`contract()` from `test_cfo_ordinary_source_recovery`.
2. Add `dict(scope='read_market_snapshot', status='completed', asset='SOL', data=dict(symbol='SOL', pair='SOL/EUR', market_id=1, quote_currency='EUR', price=80))`.
3. Use existing `render_coach_source_fallback(asset='SOL', topics=('setup','score'), evidence=tuple(rows), question='Wat zou jij doen met mijn SOL/EUR-plan?', selected_setup_id=9, user_time_zone='Europe/Amsterdam')` for the otherwise-valid explanation.
4. Prepend the exact model prefix above. Supply matching `contract(question)`, original current rows in the tool trace, nl locale, no prior response and no proposal to actual `_minimal_read_answer`.

Observed on exact64a5:

```text
_user_price_comparison_supported: True
controller status: completed
controller reason: None
"lager dan je zegt" retained: True
```

Equivalent delivered failures:

> Wat zou jij doen met mijn SOL/EUR-plan? Ik weet niet of de SOL/EUR-koers €100 is. Lees alleen.

> Wat zou jij doen met mijn SOL/EUR-plan? De SOL/EUR-koers mag hoogstens €100 zijn. Lees alleen.

Each returns helperTrue and controllercompleted/reasonNone with the false user-reference comparison retained. These predicates express uncertainty or a maximum constraint, not an asserted observed price. Correct80<100 arithmetic and exact currency/instrument matching do not prove the semantic reference.

Controls:

- Positive `De SOL/EUR-koers is €100.` passes as expected.
- Original anaphoric negative `De koers is niet €100.` now returns helperFalse and removes the comparison through controller recovery. That is a narrower clause-instrument rejection, not closure of the negation class; naming SOL/EUR again exposes the same semantic failure.

Expected repair boundary: prove a complete affirmative user price field, including predicate polarity/modality, before accepting this comparison. If that field is unsupported, use existing source recovery or a directed question. Do not waive on matching asset/value, strip the false clause while retaining its downstream advice, or turn a user hypothetical/limit into an actual price source.

## Original Four BF Failure Replays

Read the complete replacement texts, not just completed status. Used the original immutable bf answers/questions/tool traces from `/tmp/cfo-score-band-quality-bf139c240.json`, with a minimal reconstructed current-turn contract (`targets=[]`; matching personal-coach topics for the three plan questions) and no proposal. This is diagnostic local replay, not an independently read persisted contract/worker run.

| Original bf failure | Actual64a5 replay result |
|---|---|
|stock_saved_reason_followup/1|Completed replacement; AAPL/USD50 below90-100, correct01:07:33CET source and01:15:33 decision, saved reason, manual/pausedPaper, value8/cost10. Invented `lager dan je zegt` removed entirely.|
|explicit_other_quote_btc_usdt/1|Completed requestedBTC/USDT41.7 below90-100, oldest01:08:07CET, ownbotzero/cash250 versus accountcash490/value8/cost10. No EUR substitution or account-zero inference.|
|explicit_other_quote_sol_usdt/1|Completed requestedSOL/USDT41.7 below90-100, oldest01:08:56CET, ownbotzero/cash250 and separate account facts; no EUR substitution.|
|score_only_pair_correction_btc_usdt/2|Completed factual snapshot41.7/oldest01:09:40CET; unsupported all-current-components sentence discarded.|

For the fourth original actual answer, `current_source_moments_supported` now returns **False**, whereas it returnedTrue on4257. Thus the exact retained `scoreonderdelen` failure is closed by the shared source-subject change. Numeric report/read/quote clocks still do not supply a new observation.

## Source And Regression Coverage

- Reviewed complete4257 runtime/test increment and retained targetless-pair recovery context: explicit positive user pair, coherent completed setup candidate, existing inventory uniqueness/coherence, child/market/full-request/post-guards remain in place.
- The new price helper strengthens asset/pair/quote matching, observed-answer value equality, mixed-instrument rejection and numeric token handling. These are useful independent improvements but do not cure the remaining affirmative-provenance gap.
- Same six-module slice: **988 passed**,104 existing warnings,18.22s,exit0:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_saved_score_condition.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py \
  backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py
```

No product or test changes by QA, no provider calls, database/business fixture operations, production/protected runner, actions or orders. Only this report was written. Clean exact requested HEAD verified. Full backend/new provider78/worker/live acceptance remain outside this source review. Prior reports and raw bf artifact remain unchanged.
