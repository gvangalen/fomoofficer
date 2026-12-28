# Independent incremental source QA: c957df052

## Verdict

**NOT_ACCEPTED_SOURCE: one retained P2, now through a following-sentence comparison.** The original same-sentence adversarial probe is closed, and the score-fraction false refusal is closed. Descriptive-sentence-only normalization still removes the unit evidence that caused rejection while leaving a dependent comparison in another sentence accepted.

Exact HEAD verified: `c957df05268b007142f19bed04dec0e35da05e73`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
Reviewed service/test increment since3fa3cf07f, existing focused tests, and in-memory probes. No code/test changes, provider, production or protected execution. Only this report was written.

## P2: following sentence still launders the price relation

Location: `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py:362`, `descriptive_field_sentence`, and its use before `_price_relation_claim_supported` in `finn_v2_run_service.py:2677`.

Exact negative case with a valid same-pair question and explicit integer selected target:

```python
contract = {
    "question": "Wat betekent mijn SOL/EUR-plan? Lees alleen.",
    "targets": [{"setup_id": 9, "name": "Eigen plan"}]
}
draft = (
    "Voor Eigen plan. De instap (€100) en doel (€120) zijn opgeslagen. "
    "De koers is €80 en ligt dus onder die instap; "
    "je hebt nog ruimte tot dat koersdoel."
)
```

Used the public existing `evidence()` fixture in `test_cfo_coach_fact_boundaries.py`: completed selected setup9 and its exact SOL/EUR strategy, entry100/stop70/target120, unconfirmed price-level currency. Loaded existing imports/fixture through runpy; no files or database rows changed.

Observed onc957:

```text
original _price_relation_claim_supported: False
normalized _price_relation_claim_supported: True
_minimal_read_answer: completed, reason=None

Voor Eigen plan. De instap (100) en doel (120) zijn opgeslagen. De koers is €80 en ligt dus onder die instap; je hebt nog ruimte tot dat koersdoel.

De valuta van de opgeslagen prijsniveaus is niet bevestigd.
```

A shorter variant independently reproduces:

```text
Voor Eigen plan. De instap (€100) is opgeslagen. De koers is €80 en ligt daarmee onder je instap.
```

It also becomes `completed`, keeping the directional assertion after unit removal. The normalizer establishes only that the first sentence describes saved fields; the next sentence still uses those unknown-unit levels as comparable to a euro quote. Disclaimer does not validate or retract that claim.

Controller preparation: `SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': list(evidence)}},), uses_previous_response=False, turn_contract=contract))`, then `_minimal_read_answer(message=contract['question'], prepared=prepared, user_time_zone='Europe/Amsterdam')`.

To exclude an incomplete standalone-fixture explanation, also repeated with the **entire original ee70 third-turn provider answer and its actual completed tool projection**, matching selected setup ID/name derived from its active-setup read, and question `Quality BTC EUR Dagkoop 27 nov`. Appended only `De koers is €80 en ligt daarmee onder je instap.` Result: `completed`, reasonNone, unsupported comparison retained, original parenthesized euro units removed. This was an in-memory altered-draft probe, not a fresh provider-produced or persisted answer. No fixture/account identity was exported.

Expected: preserve the descriptive repair only when remaining prose does not make an unsupported price comparison dependent on the unconfirmed levels. The relation guard must remain meaningful across sentence/paragraph boundaries and anaphoric references, not only inside the sentence being normalized. Add the above controller negative cases. Do not solve this by treating the final currency disclaimer as a waiver.

## Repairs confirmed

- Previous exact same-sentence draft `Voor Eigen plan: de koers is €80 en ligt onder je instap (€100), dus je hebt nog ruimte tot het koersdoel (€120).` is no longer normalized. Controller returns `unavailable`, `price_relation_conflicts_with_source`.
- Score fractions are excluded from foreign-instrument detection; the existing fraction-preservation regression passes. Genuine numeric-leading asset/quote negatives remain covered.
- Mandatory target, parent/instrument matching, question identity and quote-preservation protections remain present. No additional concrete blocker was established in this increment beyond the cross-sentence dependency above.

## Validation and limits

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

298 passed, 104 warnings in 2.54s
```

Existing test success is retained unchanged; it does not cover the demonstrated following-sentence case. No full backend, fresh provider matrix, persistence, browser, auth, deployment or live verdict is supplied. Earlier source reports, ee70 local56/58 and prior live failures remain unchanged. Candidate source is not cleared for acceptance by this review.
