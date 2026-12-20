# Read-only Security and structural review: eb56f744467cdc0d917f32add36be23dc1ebe78f

Verdict: **NOT CLEARED**. The previously measured cross-asset *question* mismatch is closed, but an answer can still attribute a saved USD strategy amount to an unproved strategy, setup or bot. This is a source review only, not provider, CI, deployment or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-strategy-owner-proof/fomoofficer` against frozen 1025, including the new `_usd_strategy_base_claim_supported`, its `_minimal_read_answer` postcheck and the internal `saved_strategy_current_readback` exception. I ran two relevant public modules in the compatible local venv: **36 passed**. I independently probed the public AAPL stock fixture through the money verifier and finalizer in memory. The author reports 2,291 CFO and 1,229 existing runtime tests; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## P2 blocker: claim-side owner/strategy identity is not bound

The new USD base-amount helper proves a current AAPL setup → strategy graph and checks asset, pair, numeric IDs, quoted names, bot IDs and mode in `user_message`. For the *answer clause*, it checks only positive catalog asset and pair. It does not check the clause's strategy/setup ID, quoted plan name, bot ID or Paper/Live mode before certifying `$10`.

Public in-memory reproduction: use `cfo_stock_current_decision_read_context.json` and change the completed owner AAPL strategy and its inventory child currency to USD, retaining `base_amount=10`. Ask `Wat is het opgeslagen basisbedrag van mijn AAPL-strategie? Lees alleen.` The following model drafts each pass `_portfolio_valuation_unit_supported`; `_minimal_read_answer` returns **completed, unchanged**:

- `De basisinleg van mijn strategie ‘Ander AAPL plan’ is $10.`
- `De basisinleg van strategie #999 is $10.`
- `De basisinleg van setup #999 is $10.`
- `De basisinleg van bot 999 is $10.`
- `De basisinleg van mijn Live-bot 7953 is $10.`

The completed source describes the actual AAPL Paper bot and its own strategy; it does not prove those other identities or Live mode. In the same probe, `BTC-strategie` and `AAPL/EUR-strategie` in the clause correctly return False. The missing boundary is the non-asset actor/parent/mode reference in the *asserted sentence*. Validate every supplied claim-side ID/name/mode against the same setup → strategy → linked bot tuple that proved the amount; reject ambiguous or contradictory claims. Keep the existing question-side checks, source graph, time/entity/profile/turn checks, and exact arithmetic for a separately labelled native estimate.

## Other scoped boundaries

The 1025 wrong-BTC-question/AAPL-USD-source test now rejects. The normal AAPL current-strategy question with the correct `$10` amount remains completed, as does the matching Paper-bot question in the public tests. The `saved_strategy_current_readback` bypass flag is passed only for a freshly rendered internal readback after its separate target, setup and strategy checks, and is not taken from model text or client input. The changed code adds no auth or action capability. These positives do not close the claim-side attribution blocker, so the pin is not source-cleared.
