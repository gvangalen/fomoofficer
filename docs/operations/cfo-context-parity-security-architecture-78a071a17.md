# Read-only Security and structural review: 78a071a175ad644086b5386b7606c53c6c142e3c

Verdict: **NOT CLEARED**. The mixed EUR/USD saved-basis correction bypass is closed, but separating a USD price cell from an EUR basis cell exposes an existing cross-role numeric match when the optional portfolio row is absent. This is source review only, not provider, CI, deployment or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-closed-cells/fomoofficer` against frozen da874. The runtime delta is the closed-cell `_usd_saved_base_money_claim` classifier; no auth, tool, action or storage path changed. I ran the original price and USD-strategy public modules in the compatible local venv: **71 passed**. I independently probed the public AAPL USD strategy trace through `_minimal_read_answer` in memory. The author reports 2,327 CFO and 1,229 existing runtime tests; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## P2 blocker: strategy USD10 can masquerade as an AAPL/USD market quote

The new classifier properly treats an explicit price cell as separate from an EUR basis cell. But with no `read_portfolio` row, `_portfolio_valuation_unit_supported` skips USD tokens that it sees as a non-base role. The ordinary amount verifier still accepts the numeric 10 from the completed **USD strategy base amount**, even when the asserted role is **market quote**. The existing price relation check does not reject this standalone quote statement.

Public finalizer reproduction: use the completed AAPL strategy trace from `test_cfo_usd_strategy_source_scope`, retaining `read_market_snapshot.price=80 USD` and saved `read_linked_strategy.base_amount=10 USD`, and remove only the optional `read_portfolio` row. Ask `Wat betekent mijn AAPL-strategie voor mijn volgende stap? Lees alleen.` Both raw drafts below make `_usd_saved_base_money_claim` return **False**, and `_minimal_read_answer` returns **completed, unchanged**:

- `Het basisbedrag is €10; de AAPL/USD-koers is $10.`
- `Het basisbedrag is €10 (de AAPL/USD-koers is $10).`

The observed AAPL/USD quote is `$80`, not `$10`. The latter amount belongs to a different source role. A price cell may remain separate from the EUR basis only if each USD price token is positively checked against the exact completed market quote (symbol, pair/quote, market, source moment), independently of whether a portfolio row exists. A saved USD strategy amount must never certify a price. Keep the existing source/time/entity/profile/turn checks and the valid `$80` quote with EUR basis answer.

## Scoped positives

The da874 `niet €10 maar USD 10` and parenthesized bot999 basis claims now yield directed clarification without portfolio evidence. A valid EUR basis with an independent USD price, including normal sentences, table cells and parenthesized price, remains unchanged in public tests and my probe. Those positives do not close the cross-role wrong-price publication above.
