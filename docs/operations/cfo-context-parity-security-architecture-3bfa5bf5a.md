# Security + structural source review — 3bfa5bf5a7d2dbd3f19652aa588bb7430fd9d10b

**Verdict: NOT CLEARED (P2 source authority).** Read-only review of the clean `cfo-provider100-quote-question-contract` worktree against `11ddd3c6003d0d891af75de66dc5b5bf82f22ed5`. This is a source verdict, not provider, release, or live QA acceptance.

## Own checks

- Inspected the complete application diff in `finn_v2_run_service.py` and `finn_v2_responses_answer_verifier.py`, the new tests, and the canonical Security/Architecture role docs. No auth, action executor, storage, or tool schema delta in this commit.
- Ran existing public `test_cfo_usd_strategy_source_scope.py` and `test_finn_plan_price_answer.py`: **107 passed** (warnings only).
- Ran public in-memory `_minimal_read_answer` controls: exact compound AAPL/USD quote + a single USD or EUR basis completes with separate `$80` and `$10`/`€10`; requested wrong historical day clarifies; matching observation day gives attributed CET clock; extra stop request does not complete as quote only.
- Ran one additional public in-memory adversarial trace built from the existing stock fixture; no DB, HTTP, provider, protected fixture, production, or source write.

## P2 — compound answer selects one strategy while two remain eligible

`_current_saved_base_source_read` filters completed `read_linked_strategy` rows by `currency` **before** checking uniqueness (`finn_v2_run_service.py` around 2160). `_current_usd_quote_and_base_source_read` (around 2400) tries USD first, then EUR. The covering inventory check proves one AAPL/USD **setup**, but does not prove a unique strategy under that setup. The synthetic user question `Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen.` does not select a strategy or currency.

Concrete public controller reproduction: start with `_trace()` in `test_cfo_usd_strategy_source_scope.py`; alongside its completed owner strategy `12050` (AAPL/USD, USD base 10), add another completed owner strategy `12051` under the same setup `16454` (AAPL/USD, EUR base 20) to each direct read and the complete inventory's `linked_strategies`. `_answer(question, 'De AAPL/USD-koers is $80.', trace)` returns **`completed`** and `De AAPL/USD-koers is $80. Het opgeslagen basisbedrag van mijn AAPL-strategie is $10.` The second eligible strategy is omitted. This is a wrong parent-child uniqueness proof, not a quote-clock issue. The same currency-filter pattern predates this commit for the simple basis path, but the new two-field projection now turns the ambiguous compound into a completed answer and must be fixed in this source gate.

Required boundary: establish a single eligible current owner strategy for the requested setup/subject across **all** completed strategy rows and the covering inventory's child graph before choosing its currency and amount. Any second eligible strategy requires a targeted strategy choice or a proven explicit strategy selector. A USD-first preference cannot resolve owner ambiguity. Keep the separately certified current USD quote and historical day checks.

## Scoped positive boundaries and limits

The new historical path checks an exact observed instant against the requested local day; the current quote value still passes the existing market-field/clock/freshness verifier. A wrong requested day and an extra historical basis field did not complete in my controls. The completed fallback is now prevented from dropping an extra field when quote-only projection fails. These are source observations only; I did not independently test all date/time grammars, provider behavior, full backend, worker, CI, or live QA.

## P2 — matching historical observation is rejected solely for current freshness

Independent public controller control: keep the fixture's exact AAPL/USD price 80 and source-observed instant on 20 December 2026, but mark every completed market snapshot `freshness='stale'`. Ask `Wat was de AAPL/USD-koers op 20 december 2026? Lees alleen.` The controller returns `clarification_required / historical_quote_source_required` and says it has only a current observation. `_historical_usd_quote_source_read` calls `_current_usd_quote_source_read` (around 2368); the latter calls `_usd_price_fields_supported`, which requires `freshness='fresh'` for current quote claims (verifier around 2295). Thus a precise, source-attributed observation of the requested historical day cannot be used once it ages. Historical evidence should still require coherent source identity, instrument, value, and observation instant, but its historical day check must be separate from the current-quote freshness gate. This is a functional/source-contract blocker and does not justify allowing stale quotes as *current* prices.
