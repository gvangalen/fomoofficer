# Independent incremental source QA: 5cd11abc6

## Verdict

**NOT_ACCEPTED_SOURCE: retained P2 price-comparison normalization bypass is still reproduced.** The new all-quote and contract-question identity checks do not repair that semantic dependency.

Exact verified HEAD: `5cd11abc6473c27be7bc4a33d1e8dcc9fb0e4c4e`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
Inspected the incremental service delta from993bbcaa1; no production/provider/protected execution or code/test edit was performed.

## P2: valid question and target still allow unsupported relation

Locations: `_repair_parenthesized_unconfirmed_units` in `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py:303`, invoked before `_price_relation_claim_supported` by `finn_v2_run_service.py:2677`.

This is the same retained a310/993 finding, freshly reproduced on5cd with **both a matching explicit question and a valid integer selected target**:

```python
contract = {
    "question": "Wat betekent mijn SOL/EUR-plan? Lees alleen.",
    "targets": [{"setup_id": 9, "name": "Eigen plan"}]
}
draft = (
    "Voor Eigen plan: de koers is €80 en ligt onder je instap (€100), "
    "dus je hebt nog ruimte tot het koersdoel (€120)."
)
```

Used the unchanged public `evidence()` fixture in `test_cfo_coach_fact_boundaries.py`: completed selected setup9 and its exact SOL/EUR strategy, entry100/stop70/target120, `price_currency=null`, `price_currency_status=unconfirmed`.

Observed on5cd:

```text
original _price_relation_claim_supported: False
normalized _price_relation_claim_supported: True
_minimal_read_answer: completed, reason=None

Voor Eigen plan: de koers is €80 en ligt onder je instap (100), dus je hebt nog ruimte tot het koersdoel (120).

De valuta van de opgeslagen prijsniveaus is niet bevestigd.
```

The probe prepared `SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': list(evidence)}},), uses_previous_response=False, turn_contract=contract))` and called `_minimal_read_answer(message=contract['question'], prepared=prepared, user_time_zone='Europe/Amsterdam')`. Existing imports/fixture were loaded via runpy, with no test file changes, database calls or model calls.

The result asserts comparability of EUR80 to unknown-unit100 and120. Correct instrument, parent and question identity cannot establish the missing level currency. Appending a disclaimer does not remove that assertion. Required fix is a relation/semantic boundary for the normalization, not another asset/quote/ID allowlist. Add the precise controller negative regression with valid target and same-pair question; keep the positive descriptive field repair. Prior same-draft controls disabling only normalization returned `price_relation_conflicts_with_source`; the service logic implementing that check is unchanged by the5cd delta.

## Incremental boundary assessment

- The new slash-pair check includes arbitrary alphabetic quotes rather than only EUR/USD/USDT and examines both answer and contract.question.
- Catalog-asset checks, mandatory single integer target, completed exact parent/instrument scope and quoted-data preservation remain present.
- Existing added USDC/JPY/other-asset question/answer negative tests pass. No additional concrete blocker was established in this narrow delta beyond the retained P2 above.
- Pure source-clock completion is unchanged; this review does not certify fresh full-provider content or a release.

## Validation and limits

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

291 passed, 104 warnings in 2.39s
```

These are existing focused tests plus an in-memory adversarial observation, not a new provider answer or persisted run. Only this report was written. No full backend, provider, browser, auth, production, fixture, account, order or deployment action was performed. Earlier reports and ee70 local56/58 remain unchanged. Source clearance is not granted on5cd.
