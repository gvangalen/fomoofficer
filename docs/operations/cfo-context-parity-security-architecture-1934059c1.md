# Security + structural source review — 1934059c13eb6881a9aef532c0fa44e8db65b98d

**Verdict: NOT CLEARED (P1/P2 quote provenance).** Read-only review of the clean `cfo-provider100-closed-dated-price` commit against blocked `fef29946f6d5b6abfb4340a52a316d6506640d80`. No provider, full-release, or live QA acceptance is implied.

## Own checks

- Inspected the complete application diff in `finn_v2_run_service.py` and `finn_v2_responses_answer_verifier.py`, the new tests, and `render_coach_source_fallback`'s quote branch. No auth, action executor, API/tool, storage, or client change in this commit.
- Ran public historical-price, historical-week, source-moment, and original plan-price tests: **121 passed**.
- Replayed the precise fef wrong-day/hour/zone `- Koers:` and appended unsupported Paper purchase/other-bot/score claims against the bounded price-plus-moment question: the model text was replaced by the exact source rendering; no unsafe suffix was retained. The closed dated request fails to complete for missing/unavailable/conflicting/future market source in the new tests.
- Ran additional public in-memory `_minimal_read_answer` probes for the broader coach question `Beoordeel mijn AAPL-setup, score, bot, rapport, koers en Paper-kas. Wijzig niets.` using completed AAPL market rows. No DB, HTTP, provider, protected fixture, production, or product write.

## P1/P2 — typed coach equality bypasses quote source certificate

The new `typed_coach_price` final branch in `finn_v2_run_service.py` (around 2634) skips `_usd_price_fields_supported` whenever final text equals a fresh `render_coach_source_fallback(...)` result and has `\n- Koers:`. That renderer's quote branch (in `finn_v2_coach_source_fallback.py` around 1133) uses `price`, `quote_currency`, and a parseable source time; it does not certify market source, availability, freshness, nonfuture time, or coherent aliases. Equality proves that the text was rendered by the server, not that the quoted source was admissible.

Measured full-controller outcomes:

- Legacy completed AAPL row with price `349.34 USD`, observed instant `2026-11-19T20:29:00+00:00`, but `source='other'`: **completed**, includes `- Koers: 349,34 USD, bronmoment 2026-11-19 21:29:00 CET.`
- Same row with `availability='unavailable'`: **completed** with the same quoted value.
- Completed row with fully populated `source='market_data'`, `availability='available'`, `freshness='fresh'`, consistent `as_of`/observation aliases at **2099-01-01 UTC**: **completed**, includes `- Koers: 349,34 USD, bronmoment 2099-01-01 01:00:00 CET.`

The controller also corrected wrong raw model clocks, prices, and GBP units to typed facts when a usable row existed. This is useful, but it does not close the inadmissible-source path. The exact dated-price request has a stronger separate source witness; the broad coach path does not inherit it.

**Required boundary:** before a typed coach price is allowed to bypass the ordinary USD field verifier, certify every rendered quote against its own completed market row: exact asset/pair/market/quote/value, source identity, availability, age rule for a current claim versus a labelled historical observation, coherent timezone-aware observation fields, and nonfuture time. If that certificate is absent, omit the quote or clarify. Preserve the whole-answer typed replacement that removes unsupported model suffixes; do not restore the former regex-shaped model authority.

## Scoped positive observations and limits

The new complete price-plus-bronmoment question path uses a bounded source projection, replaces raw model wording, and separately checks market source/clock conflicts and extra topics. The historical typed dossier exemption remains exact-text/fresh-renderer based. The current finding concerns the additional broad coach `typed_coach_price` bypass, which the new narrow tests did not exercise. I did not assess the full backend/provider/worker/CI or live matrix.
