# Architecture source review — 68efb527a

## Scope and baseline

Read-only review of clean commit `68efb527a069844b9e0623a855557f52ab43fdbf` against `1a7b4ce0a` in `codex/cfo-plan-score-band-proof-20261219`. Inspected the new shared score-condition helper, coach coverage, typed fallback, final minimal-read boundary, and targeted tests. No provider, protected fixture, production, or deployment activity. This is source review, not runtime acceptance.

## Findings

1. **Blocker: a wrong sufficiency claim can pass by ordinary wording.** `saved_score_condition_claim_gap` applies interval checking only when `eligibility` recognizes the predicate (`finn_v2_coach_evidence_plan.py:355–372`). With saved range 61–75, `Vanaf 61 is mijn score geschikt voor mijn plan.` and `Pas bij 61 is de score goed voor mijn koopzone.` both return `None` in a pure helper probe. Both make the same false open-ended sufficiency claim as the reproduced failure. Coverage and the final minimal-read check reuse that result, so their placement does not close this vocabulary gap. A bounded fix should recognize score-conditioned fit/eligibility predicates used in normal coaching language, then retain fail-closed handling for unparsed conditions. Add these as source-level regressions and through `_minimal_read_answer`.

2. **Blocker: a false negative fit assertion can pass.** At score 70 within 61–75, `Bij score 70 voldoet mijn score niet aan de opgeslagen koopzone.` returns `None`. The clause is recognized, but `negative_fit` at line 396 only allows `voldoet` followed by optional `nu|dan|nog` and then `niet`; it misses `mijn score niet`. The point comparison at line 426 therefore treats the denial as an affirmative true claim. `Bij score 76 voldoet mijn score niet...` is conversely rejected. Negation needs to bind to the actual fit predicate and point, including intervening subject, without letting unrelated later negation invert it. Test positive and negative fit at both inclusive endpoints and just outside, in separate and compound clauses.

3. **Scope-proof blocker for typed recovery:** `saved_score_condition_recovery_subject_matches` at lines 472–477 treats any completed linked strategy with the same setup ID as a valid named or numbered recovery subject. A pure probe with selected AAPL/USD setup 9 and a `read_linked_strategy` row for strategy 999, `setup_id=9`, but `SOL/EUR` market 1 returned `True` for `Is de score vanaf 61 genoeg voor strategie 999?`. This is a foreign instrument masquerading as the selected parent. Require a positive integer strategy ID and exact symbol, pair, quote, market, and setup parent before strategy aliases can establish the single affirmative subject; otherwise leave the request with the normal resolver/clarification. The later renderer may reject this particular row, but the stated subject proof is not independently sound.

4. **Quality risk:** `De score moet minstens 61 zijn om te voldoen aan mijn scorevoorwaarde.` returns `score_condition_interval_conflict` for a 61–75 plan. That sentence states a necessary lower bound, not that 61 alone suffices. The new guard's safety bias is understandable, but it can replace useful correct coaching with a clarification. Regression cases should distinguish `moet minstens` / `ten minste vereist` from `vanaf ... voldoet/is genoeg` while preserving the upper bound in the final answer.

## Sound boundaries retained

- The new check is shared between coach coverage, the early keep-model decision, and the final minimal-read path, including an assetless follow-up. This is the right boundary location; it does not add a competing advisory service or authorize actions.
- Saved interval facts are read from a coherent completed setup and an exact score source; the typed renderer retains lower-only and upper-only configurations and states when an upper limit below 100 still excludes higher scores.
- Prior conversation evidence is owner/conversation/terminal scoped and cannot supply current typed recovery in the added final path. However, the predicate checker should not be treated as proof of overall current eligibility; it verifies only recognized score wording.
- Amount curves, cash/profile numbers, and execution controls remain separate contracts. The observed defects above are semantic claim/selector issues, not storage or action-policy changes.

## Recommendation

Keep one shared interval evaluator, but require complete predicate recognition and clause-local negation before a statement is considered verified. Strengthen strategy subject binding in the existing recovery scope proof. Re-run the targeted score-band tests, the full public matrix and independent QA after the source changes. The current commit is **not cleared for release** on this source review.
