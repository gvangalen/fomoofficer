# Security source review — 993bbcaa104ca31cab05d87d1b5c3d252984165f

Read-only review of the focused delta from `8f1cc9c43d80061ea71e9d5361c8d96702ceb9e8`. **Result: the two reported target/boolean-ID blockers are fixed; one explicit-pair refusal gap remains.** No edits, provider calls, production requests or protected QA access were performed.

The unit repair now requires exactly one explicit turn target whose `setup_id` has exact integer type and matches the positive integer active setup ID. The linked strategy's parent ID also has exact integer type. The current-turn setup and strategy must agree on symbol, pair and market and pass the shared exact-pair read scope. This closes the missing-target and `True == 1` paths from the prior review. Quoted saved data remains protected. I found no further issue in these parts of the incremental diff.

## Remaining pair gap

The new answer-text foreign-pair filter checks slash pairs only for `EUR`, `USD` and `USDT`. A selected BTC/EUR setup with an answer saying `De BTC/USDC instap (€100) is opgeslagen.` has the same catalog asset but an explicit unsupported quote. The filter misses `BTC/USDC` and can still normalize that parenthesized field. This contradicts the stated boundary that *any* explicit other pair prevents repair. Add negative BTC/USDC and BTC/JPY tests and inspect all explicit slash pairs before normalizing; do not treat an unsupported quote as a matching setup market. The normal answer verifier may reject other wording separately, but this repair itself must not make a wrong-pair field look source-bound.

I inspected the new missing/empty/multiple/bool target, boolean strategy-parent and supported foreign-pair tests. I did not independently run Build's reported 285 focused passes. This report does not imply provider/full-gate/live QA acceptance. Re-review the frozen follow-up source after the pair guard is fixed.
