# Independent source QA: a3105162e

## Verdict

**NOT_ACCEPTED_SOURCE: one concrete P2 normalization/verification bypass.** The two literal failed outputs are addressed, but unit removal can now admit an unsupported comparison between a current EUR quote and saved levels whose currency is unconfirmed.

Exact reviewed commit: `a3105162ebeccbff8e891443caecad2226a802d3`.
Baseline: `ee70c30ab5d411e4a101a715964638f69d8ede27`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.

HEAD was verified at the requested commit; the three reviewed service files had no working diff against that commit. Scope: incremental general source QA, existing focused unit tests and in-memory adversarial controller probes. No code/test changes, provider, production, protected workflow, account or fixture writes. Only this report was written.

## P2: removing units launders an unsupported price comparison

Locations:

- `backend/fomoofficer-backend/backend/services/finn_v2_run_service.py:2677`: normalization occurs immediately before the price-relation guard.
- `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py:303`: `_repair_parenthesized_unconfirmed_units` removes matching field units even when the sentence also makes a relational claim dependent on those units.
- Same verifier, `_price_relation_claim_supported`: unavailable typed market/level comparison returns true after the explicit-unit check no longer sees those units.

Exact adversarial draft:

```text
De koers is €80 en ligt onder je instap (€100), dus je hebt nog ruimte tot het koersdoel (€120).
```

Question used with the actual retained source projection:

```text
Quality BTC EUR Dagkoop 27 nov
```

Evidence was read from the unchanged public local artifact `/tmp/cfo-excluded-pair-quality-ee70c30ab.json`, journey `score_free_setup_selection`, third turn. Its completed strategy has entry100/stop70/target120, `price_currency=null`, `price_currency_status=unconfirmed`, and `market_price_comparison.status=unavailable`, reason `plan_currency_unconfirmed`. The actual market quote is independently EUR80. Contribution currency EUR does not establish level currency.

Observed pure checks on that evidence:

```text
_price_relation_claim_supported(original, evidence) -> False
_price_relation_claim_supported(normalized, evidence) -> True
```

Observed `_minimal_read_answer` result with normal normalization enabled:

```text
status=completed
reason=None
De koers is €80 en ligt onder je instap (100), dus je hebt nog ruimte tot het koersdoel (120).

De valuta van de opgeslagen prijsniveaus is niet bevestigd.
```

The comparison survives and the appended disclaimer contradicts rather than validates it. Unknown level currency prevents concluding that EUR80 is below the saved100, or that there is currency-comparable room to120.

Control: disabling only this new normalizer in memory, leaving the same draft/evidence and all other controller code unchanged, gives `unavailable`, reason `price_relation_conflicts_with_source`. No file was patched for that control. This establishes that normalization changes an otherwise rejected draft into accepted unsupported content.

The probe was also repeated by appending the exact sentence to the entire original third-turn provider answer, retaining all original plan/score/source/hold facts. Result again: `completed`, unsupported `ligt onder je instap (100)` retained. Thus it is not merely a missing-plan-facts artifact of an isolated short sentence. The standalone public unit fixture likewise reproduces it.

Repro construction used the existing `test_cfo_coach_fact_boundaries.py` imports via `runpy`, `SimpleNamespace(locale='nl', previous_response=None, response=SimpleNamespace(text=draft, tool_trace=actual_turn['tool_trace'], uses_previous_response=False, turn_contract=None))`, then `_minimal_read_answer(message=actual_turn['question'], prepared=prepared, user_time_zone='Europe/Amsterdam')`. This is a local verifier/controller probe, not a provider-produced answer or complete persisted run; no run ID was created.

Expected repair boundary: correcting a purely descriptive level label must not validate a directional/relative-price or distance-to-target assertion that depended on the removed unit. Refuse normalization for such a claim, or separately reject the relational assertion when the typed currency/comparison is unavailable. Preserve correct contribution/cash/quote currencies. A late currency disclaimer is not sufficient. Add an end-to-end negative regression for this precise controller path, alongside the existing positive descriptive-level case.

## What is confirmed repaired locally

- Faithful original ee70 third-turn answer, without the adversarial sentence: controller returns `completed`; offending parenthesized euro units are removed while its existing facts remain. The descriptive literal P2 is addressed, subject to the bypass above.
- Numeric matching is field-specific; unmatched values, contribution/quote/cost labels and two simultaneous unit tokens are left for rejection rather than rewritten. Conflicting strategy rows do not trigger this repair.
- Pure oldest-source clock completion uses the unique policy-available, clock-attested score candidate plus exact pair/market active-instrument evidence. It takes the full canonical instant from attestation, not the report/read date. The new tests cover no active source, wrong pair/market, bool market, absent clock proof, historical question, appended advice, multiple fields, missing zone and malformed emphasis. No additional concrete blocker was established in this time-field delta.
- Both repairs retain downstream checks structurally, but the P2 demonstrates that retaining the check call does not guarantee retaining its original semantics after text normalization.

## Validation and limits

Executed on requested HEAD using `/tmp/cfo-integrated-validation-venv/bin/python`:

```text
python -m pytest -q \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py
265 passed, 104 warnings in 2.60s
```

Warnings were existing dependency/schema deprecations. In-memory probes performed no model/API/database calls; no credentials were read. Focused test success does not cover the demonstrated adversarial comparison. No full backend, fresh provider matrix, persistence, browser, transport, live deployment or release verdict is supplied here. The prior ee70 56/58 local failure and earlier live NOT_ACCEPTED remain unchanged.
