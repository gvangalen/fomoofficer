# Read-only Security and structural review: b86fb38e7e8fdbe149d81f3dc5a588d65dc145a6

Verdict: **NOT CLEARED**. The new portfolio money-role boundary is bypassed by ordinary valuation wording. This is a source review only; it is not local provider, CI, deployment or live QA acceptance.

## Baseline and checks

I reviewed the clean pinned worktree `/Users/gvangalen/.codex/worktrees/cfo-provider100-five-repairs/fomoofficer` against `0149564c73794d8073b93ee798eb3dfecd7863f6`, including the changed answer verifier, current-plan subject certificate, closed two-bot decision request and finalizer. I read the canonical Security/Architecture role docs and the sanitized ALL100 failure/diagnosis reports. I ran the two new public test modules: **32 passed**. I independently exercised the public stock read fixture in memory. The author reports 2,279 CFO tests; I did not repeat that suite. I made no product edits or provider, HTTP, DB, protected fixture or production calls.

## P2 blocker: position value still borrows USD from a separate quote

The new `_portfolio_valuation_unit_supported` only enters its EUR role check when its limited `role` regex matches the sentence. With the public `cfo_stock_current_decision_read_context.json` (owner Paper AAPL `position_value_eur=8`, distinct AAPL/USD market quote `$80`), both `_portfolio_valuation_unit_supported` and `_amounts_supported` return **True** for:

- `De waarde van mijn Paper-positie in AAPL is $8. De AAPL/USD-koers is $80.`
- `De actuele positiewaarde van AAPL bedraagt $8. De AAPL/USD-koers is $80.`

The first bad wording from the prior run, `huidige waardering van $8`, is rejected, but these equivalent valuation claims are still accepted. `_amounts_supported` compares the numeric 8 to the EUR position value, while `_currency_units_supported` has USD available from the separate quote. This reproduces the same amount × unit × source-role failure without changing the owner or market facts. A finite list of valuation phrases will leave this class open. The source contract needs to bind each monetary claim to its asserted role, currency, owner bot/account, environment and source moment before numeric comparison, then run all existing answer guards on the resulting answer. Keep `$80` as a separate legitimate USD per-share quote; a labeled native USD estimate needs its own qty × quote/market/time proof and may not replace the EUR account valuation.

## Other scoped findings

The new factual two-bot path no longer requires a Paper fill, but still requires a fully consumed two-actor latest-decision question, positive owner bot IDs, read/evaluate polarity, no mutation or proposal, completed actor-bound decisions, no raw owner-source conflict, and the existing moment/entity/profile/price/amount/currency/turn checks before returning an answer or targeted clarification. It does not create an order or attribute a fill. I found no separate action or owner expansion in that delta.

The current-risk path distinguishes fresh current bot → strategy → setup proof from a historical decision/fill causal link. The new assetless crypto recovery re-proves the parent from the original owner call and matching setup/strategy/bot IDs instead of choosing a page or latest sibling. It remains read-only and requires the complete inventory/instrument graph; the new return-to-pair request reaches that existing parent selection. This source inspection does not certify the full provider behavior or the five local content outcomes. The money-role blocker prevents source clearance for this pin.
