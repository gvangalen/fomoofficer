# Read-only Security and structural review: da87404bb1931ea20748c8992bb0322af98641d1

Verdict: **NOT CLEARED**. The preposed USD basis and mixed USD price / EUR basis regressions pass, but nearest-money-token selection still lets a mixed EUR/USD saved-basis proposition carry an unsupported bot amount. This is source review only, not provider, CI, deployment or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-proposition/fomoofficer` against frozen 2118. The runtime change is the revised `_usd_saved_base_money_claim` detector used before and after the checked answer; the canonical source renderer and action/tool boundaries were not changed. I ran the original price and USD-strategy public modules in the compatible local venv: **65 passed**. I independently probed the public AAPL USD strategy trace through the finalizer in memory. The author reports the broader 2,321 CFO and 1,229 existing runtime passes; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## P2 blocker: nearest EUR token hides an unsupported USD basis claim

The detector chooses only the money token nearest each basis noun. A nearby EUR token can win even when a later USD token is the asserted correction or actor-specific basis. With the public completed AAPL USD10 strategy trace, remove only the optional `read_portfolio` row. Ask the noncanonical read-only question `Wat betekent mijn AAPL-strategie voor mijn volgende stap? Lees alleen.` Both raw drafts below make `_usd_saved_base_money_claim` return **False**, and `_minimal_read_answer` returns **completed, unchanged**:

- `Het basisbedrag, niet €10 maar USD 10, hoort bij bot 999.`
- `Het basisbedrag is €10 (USD 10 voor bot 999).`

The only attested USD basis is the current AAPL strategy; there is no bot 999 source. The first sentence explicitly retracts EUR10 and assigns the USD10 amount to another actor. The second adds an unsupported actor-specific USD amount in parentheses. With no portfolio row, the per-USD-token check treats these as a non-base role and skips them, so the finalizer publishes the model claim. Do not select only the nearest monetary token as the source-role decision. Within a saved-basis proposition, every USD money token that can modify, replace or qualify the basis must receive the exact canonical owner strategy proof or cause the existing directed clarification. Preserve distinct quote/entry/stop/target and EUR-basis propositions rather than treating all USD tokens in an answer as basis claims.

## Scoped positives

The 2118 inverse forms (`USD 10 is het basisbedrag van bot 999`) and same-paragraph price variants now clarify. The original correct `US$346,61` quote with `€25` basis, including tables and parenthesized quote, remains unchanged. The source-owned canonical AAPL/Paper USD10 answer and prior currency/estimate/risk/two-bot/parent code were not changed in this pin. The measured mixed-proposition bypass prevents source clearance.
