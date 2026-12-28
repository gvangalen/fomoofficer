# Read-only Security and structural review: 1025ce5be55d93563ab861fa7c0a6ae4fbf12465

Verdict: **NOT CLEARED**. The previously measured EUR-position/USD-quote collision is closed, but the new USD strategy amount role can still be attributed to a different requested asset. This is a source review, not provider, CI, deployment or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-proof-units-risk/fomoofficer` against frozen b86, including the changed per-USD-token verifier, native estimate proof, current risk finalizer and planned-proposal wording. I ran two relevant public test modules in the compatible local venv: **33 passed**. I independently probed the public AAPL stock fixture through `_amounts_supported` and `_minimal_read_answer` in memory. The author reports 2,280 CFO and 1,229 runtime tests; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## P2 blocker: USD base amount borrows another asset's strategy

The new `_portfolio_valuation_unit_supported` collects `strategy_facts` as `(setup_id, strategy_id, base_amount)` from any completed USD `read_linked_strategy`, but its `base_role` check only recognizes the words `basisbedrag`/`basisinleg` immediately before the money token. It does not bind that token to the asset, requested bot, setup parent, market or mode named in the proposition.

Public in-memory finalizer reproduction: start with `cfo_stock_current_decision_read_context.json` (owner AAPL plan, `read_linked_strategy.base_amount=10`), set that source strategy currency to USD, ask `Wat is het opgeslagen basisbedrag van mijn BTC-strategie? Lees alleen.`, and supply draft `Het opgeslagen basisbedrag van mijn BTC-strategie is $10.` The new valuation/unit helper, `_amounts_supported` and `_saved_entity_type_supported` each return **True**. `_minimal_read_answer` returns **completed** with the incorrect BTC sentence unchanged, although the only USD strategy amount is attached to AAPL. This is the same amount × unit × source-role family with an actor/instrument mismatch. Require one exact current owner setup/strategy/instrument graph matching the requested asset and any named bot/parent, then compare the amount/currency. An unrelated USD strategy must not supply a BTC amount. Preserve the existing source/time/entity/profile/turn checks; this check is additive, not a bypass.

## Scoped positive checks and remaining boundaries

The b86 USD8/official-EUR8 failures now return False for ordinary valuation phrasings (`waarde ... is $8`, `positiewaarde ... bedraagt $8`, `USD 8`, `8 USD`, `8 dollars`). Correct mixed `€8` portfolio value and `$80` AAPL/USD per-share quote returns True, as does a separately labelled `$8` native estimate with exact `0.1 × $80` source arithmetic. Wrong estimate quantity/total and wrong quote market or missing quote observation are negative in the public tests. This review does not claim a universal natural-language money parser.

The risk finalizer's new `stop_loss=None` statement is tied to completed strategy rows for the already resolved current setup and explicitly distinguishes a missing saved stop level from the existence of an external order. Planned-proposal wording is drawn from `persistence_status='planned'`; it does not assert a fill. I found no separate action or historical-decision-link expansion in this delta. The blocker above prevents source clearance for this pin.
