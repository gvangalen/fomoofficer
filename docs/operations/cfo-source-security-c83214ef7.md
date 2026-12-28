# Security source review — c83214ef797af0ef360a0ec39f47be46fde172f0

**Verdict: NOT CLEARED (source blocker).** Read-only review of the clean `45a1d2cdce27c419c3f3c3926610f7f9ba797b49..c83214ef797af0ef360a0ec39f47be46fde172f0` delta in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. `git diff --check` was clean. This is a source review, not provider, protected QA, deployment, or live acceptance. Build reports 2,336 focused passes; I did not independently verify that total.

## Blocker: previous Paper position can cross to a different quote

`backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1140-1177` obtains a previous held Paper bot from a completed, same-owner, same-conversation, immediate response, but keeps only `(bot_id, setup_id, strategy_id)` and base asset. It then validates the **current** inventory and portfolio. It never binds the previous portfolio bot's `price_quote_currency` or any supplied `pair`/`market_id` to the current exact instrument. `PortfolioBotData` carries `price_quote_currency` in the real portfolio adapter (`portfolio_overview_service.py:127`), so this is not merely a hypothetical missing field.

I reproduced using the public `_position_value_cost_context` fixture, with no product edit: changed only the previous completed Paper bot in `previous.tool_trace` to `price_quote_currency='USDT'`, `pair='SOL/USDT'`, `market_id=3`, leaving the current owner inventory and current bot as SOL/EUR. Calling `render_verified_portfolio_value_cost_read(...)` returned a nonempty completed projection: `Eigen Paper-bot huidige positiewaarde (Paper): €8,00` and `geregistreerde kostprijs (Paper): €10,00` for the user's “die positie” follow-up. That silently treats the earlier SOL/USDT position as the current SOL/EUR position after a pair change. The existing negative tests cover changed prior bot and strategy IDs, but not changed quote/market with those IDs stable.

Fix boundary: require a prior completed Paper snapshot with proven instrument identity, compare prior explicit quote (and pair/market when provided) with the fresh selected owner inventory/current bot, and reject any conflicting metadata or missing required identity rather than relying on base asset. Keep the existing owner/conversation/immediate/completed, single-target, positive position, valuation, and post-verifier requirements. Add a negative same IDs/base asset but different quote regression, plus positive same-instrument continuation. If market ID is not in the portfolio projection, use an independently completed prior active setup read to prove market continuity or state that market continuity is unavailable.

## Other reviewed boundaries

- The named-plan supplemental inventory read in `finn_v2_responses_read_executor.py` retains the primary read and uses empty selectors under the executor's owner binding; it adds no action path.
- `_paper_inventory_parent` checks a complete, unfiltered owner inventory, exact selected setup/bot/strategy IDs, linked children, Paper mode, catalog asset/quote/market, and coherent repeated inventory contents. I found no separate blocker there.
- The account fallback uses current completed Paper account totals, coherent repeated snapshots, and post-checks; `inventory_only` does not assert a score or decision when its corresponding completed source is absent.
- The new minimal-answer paths require read/evaluate intent, no execution intent or proposal, and rerun source-time, price, entity, profile, cost, and turn-contract checks. I found no separate action or owner bypass in those call sites.

I did not inspect protected QA fixtures, live accounts, secrets, or production. A focused pytest attempt was aborted before dispatch; the concrete reproduction above was executed directly against public fixture data and the pinned source.
