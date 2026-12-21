# Read-only Security and structural review: 11ddd3c6003d0d891af75de66dc5b5bf82f22ed5

Verdict: **scoped source CLEAR** for the measured unlabeled USD quote/source-role gap and inherited USD basis/price boundaries. This is not provider, CI, deployment, independent content or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-money-role/fomoofficer` against frozen ec38. I traced the added whole-question current quote renderer, the change to unmapped USD-token rejection, the unchanged market observation proof and the finalizer's source/turn checks. I ran the original price and USD-strategy public modules in the compatible local venv: **96 passed**. The author reports broader 2,351 CFO and 1,229 existing runtime passes; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## Source boundaries and measured behavior

An exact, read-only `Wat is de AAPL/USD-koers?` request can now produce a canonical sentence from one completed owner-read market price. It does not reuse the model's terse wording or the saved USD strategy basis. The canonical sentence is accepted only after `_usd_price_fields_supported` proves the exact USD market observation, source clock, market identity, freshness and value; the ordinary source/time/entity/profile/price/amount/currency/turn checks still apply. The question regex consumes the whole factual request, so missing quote data or an added basis/other topic does not receive a quote-only completed answer. This adds no action, auth or storage capability.

The public regressions reproduce the ec38 wrong `$10` variants (`AAPL/USD staat op`, `noteert`, `handelt op`, `=`, `waarde`) against an actual `$80` quote and return the canonical `$80` answer. With the quote read removed, the false `$10` is not completed. A separate unlabeled USD token outside that closed question now fails its role check rather than borrowing a numeric USD strategy `base_amount`. Existing labelled `$80` quote, valid EUR basis plus USD quote, native estimate and confirmed saved entry/stop/target checks remain positive in the relevant tests; wrong pair/market/clock, stale status and unconfirmed saved-level units remain negative.

This review covers the supported USD quote and basis forms. It does not claim a universal natural-language money parser or that the full 100-turn provider/content matrix passes.
