# Security + structural source review — 4408ec93af0e91d9265a8fc89281f5eb739b611c

**Verdict: scoped source CLEAR.** Read-only review of the clean `cfo-provider100-quote-parent-history` commit against blocked `3bfa5bf5a7d2dbd3f19652aa588bb7430fd9d10b`. This is not provider, full release, or live QA acceptance.

## Own checks

- Inspected the complete application diff in `finn_v2_run_service.py` and `finn_v2_responses_answer_verifier.py`, the new tests, and the canonical Security/Architecture role docs. No auth, action executor, API/tool, storage, or client delta in this commit.
- Ran public `test_cfo_usd_strategy_source_scope.py` plus `test_finn_plan_price_answer.py`: **122 passed**, warnings disabled.
- Replayed both previously measured 3bfa failures through the public in-memory `_minimal_read_answer` fixture, plus matching/wrong historical day, current stale quote, explicit hour, selected strategy, conflicting direct symbol/pair/setup, and inventory child metadata controls. No DB, HTTP, provider, protected fixture, production, or product write.

## Previously blocked boundaries

1. **Competing strategy identities:** A complete AAPL/USD owner setup with two completed linked strategies (USD10 and EUR20) now returns `clarification_required / quote_base_source_incomplete` for the unqualified quote-and-basis question. An explicit owner strategy ID 12050 resolves to its USD10 amount. A second inventory-only child also prevents unqualified selection. The new helper counts all relevant direct strategy IDs before amount/currency filtering and checks the covering inventory's complete child IDs; it no longer uses USD-first as uniqueness proof. Mutated inventory currency/base/name and direct strategy symbol/pair/setup conflicts did not complete in my probes.
2. **Historical observation versus current freshness:** A completed source-attributed AAPL/USD observation on 20 December with `freshness=stale, availability=stale` now completes the matching historical-day question with its local CET observation time. The same stale row cannot complete a *current* quote question. Wrong requested day and explicit unobserved hour remain clarification. The historical verifier still requires market source, available/stale status, coherent timezone-aware observation fields, exact instrument/price, and a nonfuture instant.

## Structural limits

The historical path certifies one recorded observation on a requested day; it does not establish a day-wide close or an intraday price at an unobserved hour. The two-field path requires a whole bounded question and independently certifies quote and saved basis. I did not assess the complete provider matrix, backend/worker/CI gates, deployment, or live content acceptance.
