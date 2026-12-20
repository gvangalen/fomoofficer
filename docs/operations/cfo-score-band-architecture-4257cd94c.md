# Read-only Architecture delta review — 4257cd94c6bfc20809b469f19f8052864127e741

Scope: bf139c240..4257cd94c in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`, plus the already reviewed source boundaries. No product edits, provider calls, protected QA access or production changes. Full backend/provider and independent QA remain separate.

## Verdict

**Not cleared:** the new user-price attribution guard has two reproducible source-binding gaps. The targetless explicit-pair recovery itself has no scoped Architecture blocker found.

### 1. User price can belong to another asset

`FinnResponsesAnswerVerifier._user_price_comparison_supported` extracts one user price and currency, then checks that the owner evidence contains one quote with that currency and an asset in the *set* of all mentioned catalog assets. It does not bind the price phrase to the same asset as the quoted market. Pure in-memory repro on this SHA:

- User: `MSFT koers is $100. Wat vind je van AAPL?`
- Evidence: completed AAPL/USD market quote $80 only.
- Answer: `De AAPL-quote is $80; dat is lager dan je zegt.`
- `_price_relation_claim_supported(..., user_message=...)` returns **True**. The $100 was about MSFT, not AAPL.

`De koers van MSFT is $100; en AAPL?` also returns True. Require a unique user-written numeric price for the **same asset/pair/quote** as the answer's attributed current quote. If the user names multiple assets and the price's subject cannot be proved, fail closed. A verified immediate subject may be used for a genuinely assetless user price, but page/model context is not authority.

### 2. Answer's own numeric quote is not checked by this comparison

The helper compares `owner_current_price < user_price` but does not parse the numeric current price attached to `lager dan je zegt` in the delivered answer. Pure repro: user `De AAPL-koers is $90.`, owner AAPL/USD $80, answer `De AAPL-quote is $100; dat is lager dan je zegt.` Both the new `_price_relation_claim_supported` and existing `_latest_quote_claim_supported` return **True** on this evidence, because the latter's latest/current marker is absent. The answer's $100 is neither the observed $80 nor below $90. For this narrow attribution claim, require the answer's quoted number/currency/instrument to equal the owner quote before checking direction. If no single answer quote is bound, reject and use the existing typed recovery.

These are defects in the new guard, not a request for a general price parser or a new advice route. Add negative tests with a second asset, an incorrect answer quote, and an ambiguous answer quote; retain the existing fractional crypto precision and true same-asset user-price positives.

## Targetless explicit-pair recovery reviewed

When `turn_contract.targets=[]`, `ordinary_coach_recovery_subject` derives a local target only from completed `read_active_setup` rows matching the one positive user pair. Repeated same-pair rows must be identical and carry one positive integer ID/name. The following existing checks still require exact pair/market, linked strategy/bot, complete coherent inventory, owner Paper context, verified score, complete affirmative request grammar, renderer coverage and the final fact/time/entity/profile/price/cost/turn guards. The later EUR asset/position/score reads in the two USDT artifacts are scoped away from the recovered USDT plan; they remain account context rather than replacing the score. No contract or stored evidence is fabricated.

The added same-chat test shows `verified_selected_setup` can recover the named EUR target with a later sibling USDT row. The real USDT typed response should also be checked with a subsequent referential turn, especially if both plan names appear in the visible answer; the targetless contract alone cannot prove that continuation. This is a validation limit, not a demonstrated blocker in this delta.

Own focused check: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py` → **292 passed**. The two price counterexamples are missing negatives in that passing slice.
