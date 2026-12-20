# Architecture review — 64a5cd371ea359476bcb4a37feb31b1119d98e90

Read-only review of the application delta from 4257cd94c6bfc20809b469f19f8052864127e741 in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. The working tree was clean. This is source review, not provider or live acceptance.

## Finding: price comparison still borrows an unrelated valid quote (blocker)

`finn_v2_responses_answer_verifier.py::_user_price_comparison_supported` (lines 304–398) requires one exact user asset/pair and observed market price, which resolves the prior cross-asset and wrong-answer-price examples when the wrong value appears in an asset-labelled quote clause. But `written_prices(answer)` gathers any qualifying price clause anywhere in the answer. A later unlabelled/anaphoric comparison clause is ignored, while the earlier correct quote passes the direction check. The full `_price_relation_claim_supported` returns `True` on this local reproduction:

- User: `De AAPL-prijs is $90. Wat vind je?`
- Completed `read_market_snapshot`: `AAPL/USD`, price `80`, `market_id=None`
- Answer: `De AAPL-quote is $80. De koers is $100; dat is lager dan je zegt.`

The claim `100 is lager dan 90` is false, and $100 is not the observed quote. The current helper still attests it because `answer_prices == {80}` and `80 < 90`. `De AAPL-quote is $80. $100 is lager dan je zegt.` also passes. Bind the compared answer value to the same proposition as `lager dan je zegt`, or refuse the comparison when that proposition has an additional unbound price/quote. Keep the existing unique owner-read market, exact pair/currency and numeric comparison checks. Add both sentence-order variants and a valid `De AAPL-quote is $80; dat is lager dan je zegt.` regression. This is a source-authority boundary, not a request for a new price/advice route.

## Other reviewed delta

The exact user asset/pair requirement, one observed market/value, answer value equality, and decimal handling correctly tighten the two 4257 examples. The `_SCORE_NOUN` extension for `scoreonderdelen` and `benchmarkscoreonderdelen` feeds the existing source-time/currentness parser; no new freshness policy or source selection is introduced by this two-line change. I found no separate blocker in that portion.

Local checks: 10 focused price/source tests passed; the above new reproduction was executed against the full price relation method and returned `True` for all three bad answer variants. Full backend/provider/live results were not checked in this review.
