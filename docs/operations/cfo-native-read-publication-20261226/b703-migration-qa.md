# b703 legacy-test migration triage

Frozen source `b7036d92419e52ec8f1fafd1a0d89106860b81c0`. Input: `/tmp/cfo-native-b703-migration-suite.log` (1,407 passed, 344 failed). This is a read-only classification of failures, not test migration or release acceptance. Every failed node, first error, first assertion when present, and test location is retained in `/tmp/cfo-native-b703-failures-partition.json`.

| Disjoint migration target | Nodes | Meaning |
| --- | ---: | --- |
| Old forced-source or rendered-answer oracle | 64 | First failure requires a preselected tool, old renderer, or pre-provider answer. Preserve factual and safety assertions while migrating the route expectation. |
| EVALUATE or bundled-source contract | 29 | b703 exposes registered owner EVALUATE reads. These failures still need native receipt/coverage negatives; an old fake response is not evidence that EVALUATE disappeared. |
| Continuity or stamped subject | 68 | Re-prove owner, run, conversation, current subject and fresh read across follow-ups/reopen. Do not treat old internal context keys as a content oracle. |
| Source identity or action **target** | 176 | Tests target owner, exact asset/pair/environment, amount/source role, or no-action. The category does not assert a production violation. Each needs a native request/DTO/result witness. |
| Uncertain | 7 | First failure does not support a safe migration judgment. |

The first-error shapes are: 51 forced `tool_choice` assertions, 81 `native_read_admission_failed`, 45 fake client `.responses` errors, 45 old internal-field `KeyError`s, 8 exhausted fake response sequences, and 114 other assertions/errors. These counts are orthogonal to the table above.

## Concrete invariants to retain

1. `test_combined_paper_cash_reads_all_assets_despite_selected_asset` (4 variants): the fake Main selects an asset-filtered Paper portfolio; the returned cash is €9,599.97 versus €10,005.45 across both bots. The adapter obeys the selected filter. This is a measured question-to-source scope error (four-step Stage 2), not a proven owner leak or a DTO that violates validated arguments. A native test should distinguish account-wide from asset-filtered totals and grade the eventual answer.
2. `test_asset_scoped_inventory_uses_explicit_asset_when_model_omits_filter`: a model-selected inventory with `asset=null` remains broad even where the user names ETH. The old test expects a forced ETH filter. The native contract needs an explicit single-asset versus collection source test; a broad owner inventory by itself does not prove a foreign source.
3. `test_named_etf_plan_read_rebinds_model_selected_crypto_quote_on_later_round`: the fake sequence proposes SPY/USDT or SPY/EUR after a stock-plan read. Keep exact-pair denial/typed unavailable tests. Do not accept a wrong quoted plan or silently substitute the catalog USD pair. The current failed assertion alone does not show what was finally published.
4. `test_stock_pair_request_never_substitutes_catalog_usd_for_eur`: native call includes the user's explicit AAPL/EUR quote, while the old oracle expected a pre-provider rejection and no quote on the read. The source contract must return pair conflict/unsupported, never a fabricated AAPL/USD answer. The assertion is a route difference, not evidence that the DTO returned the wrong market.
5. `test_read_only_inventory_rejects_unexpected_proposal_call`: native admission fails closed on the fake proposal. The old test expected a retry followed by inventory. Preserve no proposal mutation/no execution, but do not require the old retry sequence.
6. `test_mixed_pair_preflight_never_lets_unresolved_plan_identity_reach_model` and the parent/position families: the old pre-provider clarification path is gone. Native tool and source outcomes must still reject an ambiguous or wrong linked parent; no first-bot/default-parent substitution. The present `native_read_admission_failed`/old-key failures do not show a wrong owner read.
7. EVALUATE tests: the registered tool now collects owner-scoped evidence with `assessment_status`; it does not certify Main's prose. Test genuine scope coverage and missing sources using valid native receipts, then independently grade the answer.

The b703 local synthetic three-turn provider result was separately 3/3 for its narrow questions. It does not erase these 344 reds or the prior live failures. No source or test files were changed by QA.
