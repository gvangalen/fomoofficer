# Independent Source QA: 45082e91b

## Verdict

**NOT_ACCEPTED_SOURCE** on exact clean freeze `45082e91b35bcf13e874862a8a4390a8d532bca0` in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`.

The new comparison-sentence binding closes the tested cross-sentence and second-number answer-side cases. The independently retained 64a5 P2 is **not closed**: denied, uncertain and ceiling user-price mentions with the explicit instrument in that same clause still authorize a false affirmative user-price reference through the full controller.

Prior reports remain unchanged. The bf ALL78 artifact remains NOT_ACCEPTED_LOCAL74/78, raw70/78. This is a local source/controller review, not new provider or live acceptance.

## P2: User-Price Polarity Remains Unproved

Location: `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py`, `_user_price_comparison_supported` / nested `written_prices`. The added closed-copula condition binds the text **after an answer price** to the comparison. It does not validate the user's price predicate. The same extractor still accepts a number following `koers ... is niet`, `weet niet of ... koers`, or `koers mag hoogstens` as an affirmative price source.

Exact primary question:

> Wat zou jij doen met mijn SOL/EUR-plan? De SOL/EUR-koers is niet €100. Lees alleen.

Delivered draft prefix:

> De SOL/EUR-koers is €80; dat is lager dan je zegt.

Reproduction is the same public in-memory controller probe as the retained64a5 report:

- `current_rows()`/`contract()` from `test_cfo_ordinary_source_recovery`, current exact SOL/EUR setup9/strategy11, score50 and attested source clock;
- add completed SOL/EUR market1/EUR quote80;
- append the otherwise-valid explanation produced by existing `render_coach_source_fallback(asset='SOL', topics=('setup','score'), evidence=tuple(rows), question='Wat zou jij doen met mijn SOL/EUR-plan?', selected_setup_id=9, user_time_zone='Europe/Amsterdam')` after the draft prefix;
- actual `_minimal_read_answer`, matching contract/current tool trace, nl locale, no prior response and no proposal.

Observed on45082:

```text
_user_price_comparison_supported: True
controller status: completed
controller reason: None
"lager dan je zegt" retained: True
```

The user explicitly denies EUR100; correct80<100 arithmetic does not establish that the user quoted100 as the price. This is a delivered semantic error, not merely an isolated helper gap.

Both equivalent full-controller probes also return completed/reasonNone with that prefix retained:

> Wat zou jij doen met mijn SOL/EUR-plan? Ik weet niet of de SOL/EUR-koers €100 is. Lees alleen.

> Wat zou jij doen met mijn SOL/EUR-plan? De SOL/EUR-koers mag hoogstens €100 zijn. Lees alleen.

Positive control `De SOL/EUR-koers is €100.` passes correctly. The needed boundary is the complete affirmative **user** price assertion, including its polarity/modality, in addition to instrument, currency, number, observed quote and answer-side relation. Unsupported user assertions should reach existing recovery, not be treated as numeric provenance. No additional denyword or relation-specific waiver is requested.

## Improvements Independently Verified

With observed AAPL/USD80 and user price90:

| Model answer | New helper result |
|---|---|
|De AAPL-quote is $80. De koers is $100; dat is lager dan je zegt.|False|
|De AAPL-quote is $80; 100 is lager dan je zegt.|False|
|De AAPL-koers is $80; dat is lager dan je zegt.|True|

Thus the new answer-side checks address the stated Architecture reproduction without destroying the ordinary direct positive control. They are separate from the unresolved user-predicate blocker.

Reran the four retained bf actual-answer/current-tool-trace controller diagnostics on45082, using the same minimal reconstructed current-turn wrappers as the64a5 report. All return completed changed answers, correct50 for AAPL or41.7 for the requested USDT pairs, no invented `lager dan je zegt`, and no `actueel geverifieerd` promotion. The source-owned replacements and exact pair/parent checks remain effective. These are diagnostic replay checks, not a persisted runtime/process attestation or provider gate.

## Validation And Limits

Reviewed full64a5..45082 runtime/test diff with the existing425/64 targetless/currentness/price batch context. Six-module regression slice finished **992 passed**,104 existing warnings,17.17s,exit0:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_saved_score_condition.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py \
  backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py
```

No product or test changes by QA, no provider/database/business fixtures/production/protected access/actions/orders. Clean exact requested HEAD verified. Only this sanitized report was written. Fresh full backend/provider78/worker/live acceptance remain unproven here. Earlier failed source/content reports and original raw artifact are retained.
