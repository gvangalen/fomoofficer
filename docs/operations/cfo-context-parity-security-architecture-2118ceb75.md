# Read-only Security and structural review: 2118ceb755e9fd2dc03c7bf09f3a7ddfcb75c9a8

Verdict: **NOT CLEARED**. The mixed USD price / EUR basis regression is fixed, but a reversed USD-basis sentence with no optional portfolio read can again keep an unsupported bot attribution. This is source review only, not provider, CI, deployment or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-role-scope/fomoofficer` against frozen fbdaba. The delta is the local `_usd_saved_base_money_claim` classifier used by `_minimal_read_answer` before and after the checked answer, plus public tests. I ran the original price module and the USD strategy module in the compatible local venv: **61 passed**. I independently probed the public AAPL USD strategy trace in memory. The author reports the broader 2,317 CFO and 1,229 existing runtime passes; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## P2 blocker: USD base role after money token evades raw-claim boundary

The new classifier only looks for a `basisbedrag`/`basisinleg` role **before** a USD money token. When an optional `read_portfolio` row is absent, `_portfolio_valuation_unit_supported` deliberately skips non-base USD tokens; this combines with the new classifier to let an unsupported raw strategy/bot amount remain completed.

Public finalizer reproduction: use the completed AAPL/USD strategy trace from `test_cfo_usd_strategy_source_scope`, with saved USD `base_amount=10`, and remove only `read_portfolio`. Ask the read-only, noncanonical question `Wat betekent mijn AAPL-strategie voor mijn volgende stap? Lees alleen.` The raw answer `USD 10 is het basisbedrag van bot 999.` makes `_usd_saved_base_money_claim` return **False**, and `_minimal_read_answer` returns **completed, unchanged**. The same occurs for `De AAPL/USD-koers is $80; USD 10 is het basisbedrag van bot 999.` The source has no bot 999 amount. Because the question is not the whole factual USD-base form, canonical replacement does not apply; the role classifier must not treat word order or a nearby quote as proof that the claim is unrelated to a saved basis.

Keep the valid closed EUR-basis and USD-price statement (including `US$346,61 ... US$347,14. Het basisbedrag is €25`) unchanged. For raw free text, a USD token and saved-base role in either order within the same local proposition requires the exact source/subject proof or a directed clarification, regardless of optional portfolio availability. The canonical source projection and all existing action/source/time/entity/price/turn gates should remain in force.

## Scoped positives

The original `test_finn_plan_price_answer.py` module and new controls pass: mixed price, entry, stop, target and EUR basis statements are preserved; direct USD basis statements with a preceding basis role remain blocked without proof. The previous fbdaba canonical AAPL/Paper USD10 source read remains positive. The current-risk, two-bot, exact-parent and client changes are outside this small delta and were not altered. The measured reversed-word-order bypass prevents source clearance.
