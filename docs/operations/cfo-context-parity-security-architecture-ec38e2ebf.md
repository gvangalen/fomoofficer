# Read-only Security and structural review: ec38e2ebfe6e4bc383badf8d86c651c9f32359c7

Verdict: **scoped source CLEAR** for the measured USD-price/source-role repair and inherited USD-basis boundary. This does not constitute local provider, CI, deployment, independent content or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-price-source-cert/fomoofficer` against frozen 78a. I traced `_usd_price_basis_cells`, `_usd_price_fields_supported`, its finalizer call and the existing saved-level currency and source-moment checks. I checked the actual `MarketToolAdapter` / `ToolExecutionService` timestamp contract: for `read_market_snapshot`, `data.as_of` and outer `as_of` are the producer's `source_observed_at`, not read time. I ran the original price module and USD-strategy module in the compatible local venv: **88 passed**. I independently repeated the two 78a wrong-price replies and correct controls through the public in-memory finalizer. The author reports broader 2,343 CFO and 1,229 existing runtime passes; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## Source boundaries and measured results

Each recognized USD price cell is now checked against its own field: a market quote must match one completed fresh `read_market_snapshot.price` with exact symbol, USD quote, stock/ETF null market or crypto exact pair/positive market, `market_data` origin, available status and a coherent timezone-aware observation clock. The bounded legacy alias accepts matching `data.as_of == outer.as_of` when explicit observation fields are absent; if explicit fields are supplied, they must agree. It does not use a generic `read_at` or arbitrary tool timestamp. Entry, stop and target cells use their matching saved strategy fields only when `price_currency_status='confirmed'` and `price_currency='USD'`; a USD market quote cannot assign a unit to unconfirmed saved levels. Strategy `base_amount` is not a price source.

My no-portfolio in-memory repeat returned `clarification_required / usd_price_field_unverified` for both formerly published false `$10` AAPL/USD quotes, including the parenthesized price beside EUR10 basis. The true `$80` quote and mixed `€10` basis plus `$80` quote completed unchanged. The original correct AAPL price/entry/stop/target sentences and table forms remain positive in public tests; wrong price, wrong instrument/pair/market, missing/conflicting observed clock and unconfirmed saved-level unit are negative. The prior canonical USD-basis actor/source projection and its safeguards are unchanged.

This review is limited to the supported USD quote and saved-price forms. It is not a universal semantic money parser, and it does not certify the full 100-turn provider/content matrix.
