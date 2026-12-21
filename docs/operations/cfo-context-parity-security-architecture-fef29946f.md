# Security + structural source review — fef29946f6d5b6abfb4340a52a316d6506640d80

**Verdict: scoped source CLEAR.** Read-only review of the clean `cfo-provider100-historical-price-source` commit against cleared `b61467eccd610edbaa16ded5794d7c81556da92a`. This is not provider, full-release, or live QA acceptance.

## Own checks

- Inspected the complete application diff in `finn_v2_run_service.py` and `finn_v2_responses_answer_verifier.py`, the new tests, and the historical typed renderer `complete_historical_week_exit_moments`. No auth, action executor, API/tool, storage, or client change in this commit.
- Ran public historical price, historical week, source-moment, and original plan-price tests: **110 passed**.
- Ran public in-memory `_minimal_read_answer` controls on the legacy completed market row: raw model `- Koers` with correct value/time, wrong 999 USD value, wrong GBP unit, and wrong CET time, plus free current-quote prose. All completed through the existing owner-source typed coach renderer where available; the delivered answer used the actual 349,34 USD at 21:29 CET and did not retain any bad raw clause. No DB, HTTP, provider, protected fixture, production, or product write.

## Security and structural boundary

The new legacy dated-price exception requires a complete market row with a timezone-aware `source_observed_at_utc`, matching any supplied observation aliases, exact asset, USD quote currency, market source if supplied, accepted availability, finite matching price, and a nonfuture observation. It is not available to free current-quote prose. The existing final answer path still applies source-moment and other fact checks before the USD field check.

The historical dossier exemption is narrower: final text must equal `complete_historical_week_exit_moments(... typed=True, include_selected_review_id=True)` freshly rendered from the current owner-read evidence. The renderer separates recorded exit-review quote, Paper execution quote, FX factor, decision and week clocks; it does not take arbitrary model values. The USD field verifier is skipped only for that exact typed text. The prior whole-question, owner/bot, quote/basis, current freshness and historical day boundaries were not changed by this delta.

## Limit

`_usd_price_fields_supported` recognizes a legacy dated `- Koers:` syntax but does not itself compare the literal clock to the source clock. That comparison is enforced by the surrounding source-moment/typed recovery path; the wrong-clock full-controller probe yielded the correct typed time. This scoped review does not certify every possible free-text grammar or the full provider/backend/worker/CI and live matrix.
