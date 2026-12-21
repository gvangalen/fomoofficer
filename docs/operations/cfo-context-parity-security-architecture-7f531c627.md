# Security + structural source review — 7f531c62772508372f1e3a044506dce213e8e7c7

**Verdict: scoped source CLEAR.** Read-only review of the clean `cfo-provider100-market-certificate` commit against blocked `1934059c13eb6881a9aef532c0fa44e8db65b98d`. This is not provider, full-release, or live QA acceptance.

## Own checks

- Inspected the complete application diff in `finn_v2_run_service.py`, `finn_v2_responses_answer_verifier.py`, and `finn_v2_factual_source_answer.py`, plus new public tests and the typed coach renderer. No auth, action executor, API/tool, storage, or client change in this commit.
- Ran public historical-price, historical-week, source-moment, and original plan-price tests: **134 passed**.
- Replayed the three measured 193 broad-coach failures through public in-memory `_minimal_read_answer`: market row `source='other'`, `availability='unavailable'`, and future `source_observed_at_utc` each returned clarification without the USD quote. A valid legacy completed row with explicit UTC observation still returned a dated USD quote. A same-asset malformed extra market row did not produce the quote; an unrelated BTC row did not invalidate the AAPL quote. No DB, HTTP, provider, protected fixture, production, or product write.

## Security and structural boundary

The new `_usd_market_observation_certificate` is evaluated before the broad typed-coach price exception. It requires one coherent completed market observation with the catalog asset, canonical quote/pair/market shape, finite positive price, admitted market source and availability, timezone-aware observation aliases, and a nonfuture instant. Missing legacy outer metadata is accepted only when the server `read_market_snapshot` row carries an explicit UTC observation; an `as_of`-only fallback requires matching market-adapter source and both observed aliases. A generic read clock is not used as a substitute.

The narrow price-and-bronmoment answer is also source-rendered from that certificate. The ordinary current quote verifier retains its fresh-age requirement. The typed historical dossier now refuses future price, FX, decision, exit, or week clocks before its exact-rendered-text exception. The original owner/parent, price role, whole-question, turn, and action boundaries are not relaxed by this delta.

## Limit

The certificate proves one recorded observation and its instant. It does not assert that a stale observation is a current quote or that a historical observation represents an entire trading day. This source review does not certify the full backend/provider/worker/CI gates, deployment, or live content matrix.
