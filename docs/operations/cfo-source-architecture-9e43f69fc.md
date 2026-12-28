# Architecture review — 9e43f69fcdddb735003eb19373236de244a1a5b1

## Scope and checks

Read-only comparison with `07d6ab8b9dce862649038626cb3a856b1aff4090`, focused on `render_verified_portfolio_value_cost_read`, `_paper_inventory_parent`, the portfolio producer, and new factual value/cost regressions. Working tree was clean at the pinned SHA. I ran the factual value/cost slice: **56 passed**. This is source review, not provider or live acceptance.

## Finding — scoped blocker

The duplicate-bot fix itself is sound for an account-wide prior snapshot: the helper now passes the full previous `bots` list into `_paper_inventory_parent`, whose selected mode demands exactly one occurrence of the bot ID. It also compares every prior `read_portfolio` snapshot via `_account_snapshot_facts`, which ignores retrieval time but preserves materially different holdings, valuation and source fields. The new tests cover a duplicate ID under another asset/parent and conflicting, Live or unavailable repeated snapshots.

However, `render_verified_portfolio_value_cost_read` requires `row.get('asset')` to be empty for **current** portfolio reads (lines 1135–1138), but not for `prior_reads` (lines 1155–1160). This is a material source boundary: `PortfolioToolAdapter.execute(asset=...)` forwards the asset into `project_portfolio`, which filters `bots` to that symbol, while the read executor exposes the selected asset in the evidence row. A previous asset-scoped Paper read can therefore have one visible bot even when another asset's bot with the same ID exists in the account. Passing the full *filtered* list to `_paper_inventory_parent` cannot prove global uniqueness. Require every previous portfolio evidence row to be account-wide (`asset is None`), as already required on the current turn, and add an end-to-end negative with a prior asset-scoped snapshot plus a positive account-wide control. This closes the whole-account premise of this route.

## Prior scoped inventory design

The separately observed prior setup inventory can legitimately be complete for `SOL/USDT` without being globally unfiltered. A private opt-in for **previous** selected-setup proof is architecturally reasonable if it retains complete/count/list checks, proves the one selected setup ID and exact name, parent IDs, symbol/pair/quote/market and linked bot/strategy, and accepts only null filters or filters equal to the selected setup's asset, quote and timeframe. The prior portfolio must remain account-wide and all prior snapshots coherent; the current-turn inventory should retain its global proof. The opt-in must not turn a filtered inventory into a global uniqueness claim or fabricate a new evidence row. Tests should include a valid scoped prior inventory, wrong pair/timeframe, partial/count mismatch, duplicated selected ID, conflicting repeated inventory, and duplicate bot ID in the prior account portfolio.

## Release boundary

The reviewed pin is **not source-cleared** until the prior portfolio scope is enforced. The prior inventory observation is a separate availability issue to repair under the bounded selected-parent proof above. No auth, action or storage paths were changed in this delta. Independent content QA and live acceptance remain separate.
