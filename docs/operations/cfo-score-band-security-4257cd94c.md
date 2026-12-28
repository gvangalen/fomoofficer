# Security source review — 4257cd94c6bfc20809b469f19f8052864127e741

Read-only review of clean isolated source in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`, delta from `bf139c240c42daccc6e8b2ab5ce95214eb7aa3f2`. Prior source reports apply to unchanged code.

**Verdict: NOT CLEARED for the new user-price attribution guard.**

## P2 — cross-asset and cross-pair user-price attribution

`FinnResponsesAnswerVerifier._user_price_comparison_supported` accepts one price written near “prijs/koers” and one observed quote with the same currency. It checks the observed asset only for membership in all assets mentioned anywhere in the message; it does not bind the user's price to that asset or positive trading pair. I independently invoked the pure method with BTC/EUR observed at €50:

- Message “Wat is mijn BTC/EUR-positie? De ETH/EUR-prijs is €80.” plus answer “BTC is lager dan je zegt.” returned **True**, wrongly treating the ETH price as the user's BTC price.
- Message “Wat is BTC/USDT? De BTC-prijs is €80.” with that same BTC/EUR observation and answer also returned **True**, although the requested pair is BTC/USDT.

The guard must require the user-stated price's exact asset/pair to match the observed quote, or refuse ambiguous/mixed price questions. Add both negative regressions. Existing lower/higher arithmetic and positive finite-price checks do not repair an incorrect attribution key.

## Other scope checked

The targetless candidate in `ordinary_coach_recovery_subject` is limited to one positive explicit pair and one coherent completed setup row, then follows the existing inventory, parent, whole-request and post-answer checks. I did not find an owner/action authority expansion in that part. The price-failure path now attempts source-bound recovery before a reduced readback; it should remain contingent on the existing verified subject/contract and must never rehabilitate the rejected price comparison. No auth, order executor or permission schema changed.

I inspected the complete three-service-file delta and relevant tests. I did not run full backend, provider, protected QA, CI or production. This source verdict is not a statement about those gates.
