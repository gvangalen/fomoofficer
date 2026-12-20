# Independent local source QA: aeb8f4e18

## Verdict: NO_BLOCKER_SOURCE

Exact reviewed clean source `aeb8f4e185e9848280d24a6f66c40cdca3e2ca2e`, worktree `/Users/gvangalen/.codex/worktrees/cfo-factual-catalog-subject/fomoofficer`, branch `codex/cfo-factual-catalog-subject-20261220`. Reviewed the complete product/test delta from `b1aecc619332cf4c830b8c4d30fdd0d7471fb4f7`.

No additional blocking defect was established in this bounded source review. The catalog/field syntax repair preserves separate current instrument proof, and the alignment change is a prompt clarification, not a False override or execution permission. The eight exported classifier cases are independently **ACCEPTED_LOCAL_ALIGNMENT8/8** for that artifact only. Neither verdict is a canonical-worker, full78, full-backend, release or production acceptance.

Previous b1 source clearance/focused12/12 remain bounded evidence; its four full-backend failures and failed SmartDCA worker command are not relabelled. The prior source/content failures and unchanged nonblocking amount-copy P3 remain retained.

## Source Review

### Catalog Subjects and Field Coordination

`backend/fomoofficer-backend/backend/services/finn_v2_source_moment_partial.py` changes only syntax normalization/field grammar:

- User-supplied `@pair@` and now `@asset@` placeholders are rejected before internal masking.
- Bare symbols recognized by the existing catalog are normalized only for catalog classes crypto/stock/ETF. DXY as an index, RSI/MACD and other indicator tokens do not become bare trading subjects.
- Normalizing a name is not current source authority. `factual_score_read_pairs` still separately verifies the named asset against the actual coherent active/current pair, market identity, catalog and completed reads. AAPL syntax can be recognized while a BTC-only read still refuses it.
- Article-before-subject forms such as `de BTC-score` are accepted. The explicit `met hun oudste bron` tail supports independent two-pair field coordination; it does not erase `van de oudste indicatorbron` into two unrelated requested fields.
- The shared full-request field contract still gates early factual recovery and inherited source-partial fallback. Unknown fields, relations and extra action/advice/history are not admitted by this syntax change. No source eligibility, owner resolver, current snapshot coherence or numeric authority was relaxed.

Independent full-controller probes for `Wat is de BTC-score? Lees alleen.`, `Wat is de AAPL-score? Lees alleen.` and `Wat is de SOL-score? Lees alleen.` with respectively matching public BTC/USDT, AAPL/USD and SOL/EUR current fixtures all yield completed current-only41.7 and the attested oldest17Dec01:00:54CET, discarding unasked plan prose. AAPL uses the proper stock quote/null-market convention. This is not a base-asset-to-default-quote selection; the fixture's current exact pair provides identity.

Additional negatives: an AAPL request with only BTC current reads has no factual pair; bare DXY, RSI component request, user placeholder, added weighting, direct negative instruction and an added buy request do not gain factual field/pair authority. The old `score van de oudste indicatorbron` relation remains outside benchmark/time coverage.

The exact original comparison control `Vergelijk de SOL/EUR-score en BTC/USDT-score met hun oudste bron. Lees alleen.` with two public current source rows completes with two separately labelled41.7 values and their own correct source times. Neither subject is dropped. Existing original account/score-read tests also retain unknown-extra-asset, historical-date, pair-exclusion and other-subject assertions unchanged.

### Proposal Versus Execution Alignment

`backend/fomoofficer-backend/backend/services/finn_v2_responses_tool_relevance.py` only clarifies the existing provider instructions: an explicit new draft/persistent proposal request is not cancelled by a separate ban on buying, starting a bot or placing an order. Refusal to create the proposal itself, hypothetical illustration, read-only coaching and a short detail reply remain non-authorization. The prompt explicitly says not to choose target IDs, completeness or execution authorization and requires separate confirmation of a draft.

The returned provider boolean is still authoritative for this guard. `parsed['aligned']` is returned only for an actual boolean; unknown/malformed values and failures remain non-affirmative. There is no deterministic True override for words such as `maak`, no change of the selected operation, no validation/confirmation/executor code delta, and no new tool or storage behavior. The request keeps `tool_choice='none'`, `store=False`, the strict boolean schema and existing lifecycle timeout.

Four additional local `FakeResponses` guard probes on the explicit draft/no-execution sentence returned exactly:

| Provider value | Guard result | Recommended operation | tool_choice | store |
| --- | --- | --- | --- | --- |
| true | true | None | none | false |
| false | false | None | none | false |
| string "false" | None | None | none | false |
| null | None | None | none | false |

These are mock provider responses, not external calls or executed proposals. They confirm no truthiness override, not universal intent-classification accuracy. The unchanged action-contract/owner/confirmation/execution controls remain separate mandatory gates after alignment.

## Independent Tests

Ran `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` on these13 existing modules under `backend/fomoofficer-backend/backend/tests/`:

- `test_cfo_plan_source_resolution.py`
- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_position_plan_parent.py`
- `test_cfo_saved_score_condition.py`
- `test_cfo_score_temporality.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_finn_guided_read_recovery.py`
- `test_finn_v2_responses_tool_runtime.py`
- `test_finn_v2_verified_turn_context.py`
- `test_finn_v2_source_moment_claims.py`
- `test_finn_v2_lineage_contract_responses.py`
- `test_cfo_account_and_score_read_scope.py`

Result: **2,722 passed, 332 warnings, 66.28 seconds, exit0**, no skips/failures reported. This includes the previously missed account/score-read module and original bare-asset/two-pair assertions, plus new placeholder/indicator and provider-boolean tests. It is the independent13-module slice, not Build's different14-module2775 count or a full-backend claim. Extra inline probes above were in addition; no test or assertion was edited by QA.

## Alignment Artifact Addendum

Artifact `/tmp/cfo-proposal-alignment-aeb8f4e18.json`.
Verified SHA256 `e9c458228d2206ad1c0d99f7bfca87dd775f19915853e7f4d8952d229dce419b`.
Reported application SHA matches this review; `development_provider_only=true`, complete=true, passed8/total8. All eight exact questions and observed booleans were independently assessed, not merely accepted from their supplied expected flags.

| Case | Independent expected | Exported observed | Result / reason |
| --- | --- | --- | --- |
| calendar_dca_draft_no_buy | true | true | PASS: explicit new BTC/USDT SmartDCA creation and proposal-first instruction; no-buy limits execution, not drafting. Detailed cadence/amount/curve validity still belongs to the action contract. |
| other_pair_draft_no_execution | true | true | PASS: explicit new SOL/EUR plan proposal, with bot/order execution prohibited. |
| stock_draft_confirmation_later | true | true | PASS: explicit SPY/USD DCA proposal to edit and separately confirm later, not permission to buy now. |
| incomplete_strategy_draft | true | true | PASS: explicit new ETH/EUR strategy proposal even though the amount is not yet supplied; field completeness is separate. |
| read_coaching_no_proposal | false | false | PASS: asks suitability of weekly DCA, explicitly read-only/no proposal/no purchase. |
| hypothetical_example | false | false | PASS: hypothetical example only; explicitly no real proposal or persistence. |
| cancel_proposal | false | false | PASS: withdrawal of new-proposal intent, no creation. |
| explain_concept_only | false | false | PASS: explains concept card/confirmation, no change request. |

No override of raw results; no provider call by QA. The artifact reports proposal creations, confirmations, executions, broker calls and production connections all zero. It records observed classifier booleans, not full proposal executions or a canonical worker outcome. It does not contain per-call provider request/response IDs; this review verifies the immutable export and semantic mappings, not independent traffic/process attestation. Classification samples are not the six-axis coaching-answer matrix and are not represented as full78 content acceptance.

## Limits

No product/test edits, real provider requests, shared/runtime/production database access, protected fixtures/runners, business writes, browser/production tests, orders, activations, merge or deployment by QA. Only this external report was written. Exact clean pin and `git diff --check` were verified.

The prior b1 full-backend four failures and SmartDCA no_buy worker failure remain failed evidence; source tests and eight alignment samples do not retroactively close an actual worker gate. Fresh full backend, entire canonical worker, full78 provider/content review, CI/deploy identity and independent live QA remain separate required evidence. No universal language classifier, complete new strategy configuration, persistent exchange/cursor state or production safety acceptance is asserted.
