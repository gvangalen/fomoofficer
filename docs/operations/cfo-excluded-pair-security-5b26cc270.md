# Security source review — 5b26cc270cb5ef124fe1a1b39a57e0f93ecf2602

Read-only review of the product delta from `df1b1c6ab7b0ca5915b7e45d6f12f6ba5774cd1f`. **Result: blocker; do not treat this commit as Security-cleared.** No production, provider or protected QA calls were made.

## Blocker: preceding uncertainty can hide a later purchase assertion

`portfolio_cost_claim_supported` splits at sentence endings, semicolons and newlines, then exempts a matched purchase claim if any uncertainty phrase appears earlier in that clause. A contrastive clause can therefore pass an unsupported assertion:

```text
Het is niet bewezen, maar de positie is oorspronkelijk voor €10 gekocht.
The acquisition is unproven, but the position was purchased for €10.
```

With a completed `read_portfolio` row, I ran the pure helper locally: both examples returned `True`; the plainly positive Dutch assertion returned `False`. The uncertainty refers to an earlier proposition; the text after `maar`/`but` still claims a specific acquisition the portfolio read cannot prove. This bypasses the intended new guard in the universal minimal-read boundary. Add negative regressions for both languages and bind uncertainty to the purchase proposition, or validate each contrastive subclause independently. Rerun the same helper and the source-bound recovery tests after the fix.

## Other checks

The new boundary is read-only and does not add auth, DB, bot or order capability. It checks generated portfolio/coach fallback text again with the existing time, entity, profile, price and turn-contract guards. The no-source path asks a targeted question without inventing a purchase. I inspected the tests for registered cost, separate fill, quoted profile goal/entity names and ordinary negated/hypothetical wording. Those checks do not cover the contrastive bypass above. Build's reported 309 focused passes and retained replay are not my own test result and do not resolve this blocker.

Fresh full backend/provider gates and independent live QA remain separate acceptance evidence.
