# Architecture review — 45082e91b35bcf13e874862a8a4390a8d532bca0

Read-only incremental review from clean 64a5cd371ea359476bcb4a37feb31b1119d98e90 in the repair worktree. This is source review, not runtime or release acceptance.

## Result: prior blocker fixed; one mixed-pair blocker remains

The new comparison-clause check in `finn_v2_responses_answer_verifier.py::_user_price_comparison_supported` binds each `lager/hoger dan je zegt` phrase to an adjacent price field in its own sentence. The previously accepted answer `De AAPL-quote is $80. De koers is $100; dat is lager dan je zegt.` now fails. User-price partial grouping and nondecimal tokens also fail closed. Seven focused tests selected by price comparison/attribution passed.

**Blocker:** a comparison-bearing clause with the wrong quote is skipped, after which a valid earlier clause attests the entire answer. For user `De AAPL-prijs is $90. Wat vind je?`, completed AAPL/USD market snapshot price $80, the full `_price_relation_claim_supported` returned `True` for:

> De AAPL-quote is $80; dat is lager dan je zegt. De AAPL/EUR-koers is €70; dat is ook lager dan je zegt.

`written_prices(answer_claim=True)` gathers comparison clauses. Its `clause_pairs` mismatch branch currently uses `continue` even when `claims` is nonempty (around line 347). Thus the unsupported EUR comparison is omitted and the earlier USD $80 makes both `lager` directions pass. An answer clause containing a comparison must return unsupported on mismatching asset pair/quote, not be ignored. Preserve the existing one-instrument, observed owner quote and same-clause checks. Add the above mixed-clause regression and a single valid USD comparison regression. This is the same source-authority boundary as the price repair, not a new advice route.

I also observed that a separate unlabelled later price assertion can coexist with a valid comparison and this method returns `True`; that is outside the comparative proposition and needs coverage by the broader quote-claim checks if it is in scope. I did not treat it as a separate blocker for this narrow comparison delta.
