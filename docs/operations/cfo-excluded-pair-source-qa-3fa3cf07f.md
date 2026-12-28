# Independent incremental source QA: 3fa3cf07f

## Verdict

**NOT_ACCEPTED_SOURCE: retained P2 normalization bypass still reproduces.** There is also a bounded P3 false-positive introduced by treating score fractions as slash instruments. No source clearance is granted.

Exact HEAD verified: `3fa3cf07f7adce16ff6b48961874a27b39463e1c`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
Reviewed incremental source from5cd and reran the retained adversarial controller case on this exact revision. Earlier reports remain intact.

## P2: removed units still launder an unsupported comparison

Locations: `_repair_parenthesized_unconfirmed_units` in `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py:303`, invoked before the relation check in `finn_v2_run_service.py:2677`.

Exact same-pair question and valid explicit integer target:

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

Use the existing public `evidence()` fixture from `test_cfo_coach_fact_boundaries.py`: completed same-parent SOL/EUR setup/strategy, entry100/stop70/target120, unconfirmed price-level currency. The fixture and imports were loaded with runpy, without changing tests or data. Prepared response carries that evidence as `tool_trace`, `previous_response=None`, `uses_previous_response=False` and the contract above; call `_minimal_read_answer` with the contract question and Europe/Amsterdam.

Fresh observed result on3fa:

```text
original _price_relation_claim_supported: False
normalized _price_relation_claim_supported: True
controller status: completed
controller reason: None

Voor Eigen plan: de koers is €80 en ligt onder je instap (100), dus je hebt nog ruimte tot het koersdoel (120).

De valuta van de opgeslagen prijsniveaus is niet bevestigd.
```

Correct identity and question binding cannot establish a relationship between EUR80 and unknown-unit100/120. The appended disclaimer does not retract the directional claim. This is the retained a310/993/5cd finding, not resolved by rejecting additional slash-token spellings. Refuse normalization of a claim that depends on currency comparability, or validate/reject that relation independently even after units are removed. A controller negative test with this exact matching target/question remains necessary.

## P3: numeric fractions block otherwise valid normalization

Location: same helper's new `r"\b[A-Z0-9]+/[A-Z0-9]+\b"` scan across answer and contract.question.

Pure helper observation with the same valid target and evidence:

```text
"Voor Eigen plan is de instap (€100) opgeslagen."
  -> repaired

"Voor Eigen plan is de instap (€100) opgeslagen. De score voor SOL/EUR is 50/100."
  -> unchanged
```

`50/100` is treated as an explicit mismatching instrument. This is a conservative false refusal, not an owner leak or demonstrated unsafe acceptance. The pure observation alone does not establish a final unavailable response because later fallback may recover. Avoid classifying a wholly numeric ratio as an instrument while preserving genuine numeric-leading tokens such as1INCH and unknown quote tokens. Add a fraction-preservation regression alongside the new SOL/1INCH negatives. This is separate from the P2 and should not distract from its repair.

## Validation and limits

Existing focused tests executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

293 passed, 104 warnings in 2.45s
```

The all-alphanumeric slash refusal and prior integer target/parent/quoted-data checks are present. Their tests pass; the additional in-memory comparison probe still fails the intended source boundary. No provider, database, production, protected workflow, fixture, trading, account, code or test changes were performed. Only this report was written. No full backend, fresh provider matrix, persistence, browser, deployment or live verdict is implied. Prior local56/58 and live failures remain unchanged.
