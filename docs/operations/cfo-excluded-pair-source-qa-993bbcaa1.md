# Independent incremental source QA: 993bbcaa1

## Verdict

**NOT_ACCEPTED_SOURCE: the earlier P2 relational-claim normalization bypass remains reproducible.** The new parent/target/quoted-data protections are useful, but they do not address whether a comparison itself depends on the removed unit.

Exact HEAD inspected: `993bbcaa104ca31cab05d87d1b5c3d252984165f`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
Compared the source/test delta since `a3105162ebeccbff8e891443caecad2226a802d3`, retaining the prior source findings rather than treating them as resolved by new identity checks.

## P2: valid selected parent does not attest price comparability

Locations:

- `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py:303`, `_repair_parenthesized_unconfirmed_units`.
- `backend/fomoofficer-backend/backend/services/finn_v2_run_service.py:2677`, normalization before the price-relation checks.

Reproduced using the existing public `evidence()` fixture from `test_cfo_coach_fact_boundaries.py`, including exact completed SOL/EUR setup9, its same-parent strategy, unconfirmed price-level currency, entry100, stop70 and target120. This time the reproduction supplies the newly mandatory **explicit integer target**, not the earlier target-free preparation:

```python
contract = {"targets": [{"setup_id": 9, "name": "Eigen plan"}]}
question = "Eigen plan"
draft = (
    "Voor Eigen plan: de koers is €80 en ligt onder je instap (€100), "
    "dus je hebt nog ruimte tot het koersdoel (€120)."
)
```

Pure checks:

```text
_price_relation_claim_supported(draft, evidence) -> False
normalized = _repair_parenthesized_unconfirmed_units(draft, evidence, contract)
_price_relation_claim_supported(normalized, evidence) -> True
```

Actual `_minimal_read_answer` result on this exact commit with that contract:

```text
status: completed
reason: None
text:
Voor Eigen plan: de koers is €80 en ligt onder je instap (100), dus je hebt nog ruimte tot het koersdoel (120).

De valuta van de opgeslagen prijsniveaus is niet bevestigd.
```

The saved-level unit is unknown, so the relationship to EUR80 and the stated room to target120 cannot be established. Correct same-owner, same-parent and same-instrument identity does not fill the missing level currency. The disclaimer does not undo the preceding directional comparison.

Control on the same commit, in memory only: bypass the new normalization by replacing it with an identity function accepting the same three arguments. The otherwise identical controller preparation returns `unavailable`, reason `price_relation_conflicts_with_source`. Thus the normalization still converts a rejected claim into accepted unsupported content, even with a valid explicit selected target.

Probe preparation used `SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(text=draft, tool_trace=({'result': {'results': list(evidence)}},), uses_previous_response=False, turn_contract=contract))`, then `_minimal_read_answer(message=question, prepared=prepared, user_time_zone='Europe/Amsterdam')`. The fixture/imports were loaded with `runpy`; no file or database record was patched. No provider or persisted runtime was involved.

Expected: descriptive removal of an invented unit must not validate an unavailable relative-price/distance/target claim. Preserve or reject that semantic dependency independently of matching IDs and numeric saved values. A controller-level negative regression with the exact sentence and valid selected target is still needed. This is the same retained P2, not a new unrelated issue.

## Other reviewed boundaries

- One explicit integer turn target is now mandatory. Missing, boolean and multiple targets do not authorize repair.
- Strategy setup parent is an exact integer; active setup identity and pair/market/symbol must agree. The helper also uses exact-pair read scoping.
- Other explicit answer assets/pairs suppress repair instead of allowing same-valued foreign labels to be normalized.
- Standard quoted text spans are retained, including attributed portfolio-goal text; a separate descriptive saved-level field can still be repaired.
- Time-only source-field repair is unchanged from the prior review. No additional concrete blocker was established in this incremental inspection. The tests cover the explicitly added identity and quotation boundaries, but not the surviving relational bypass above.

## Validation and limits

Executed on requested HEAD:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py

285 passed, 104 warnings in 2.37s
```

The controller/pure probes are additional local observations, not added tests or a modification of the raw test results. No code, tests, provider, production, protected fixtures, credentials, accounts or trading state were changed. Only this report was written. No full backend, fresh provider matrix, persistence, browser, deployment or live acceptance is claimed. Earlier a310 source failure and ee70 local56/58 remain retained; this report supersedes the source assessment only for the exact993 commit and still finds the same blocker.
