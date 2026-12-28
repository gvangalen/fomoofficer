# Security source review — c957df05268b007142f19bed04dec0e35da05e73

Read-only review of the focused delta from `3fa3cf07f7adce16ff6b48961874a27b39463e1c`. **Result: one remaining semantic-laundering blocker.** No edits, provider calls, production requests or protected QA access were performed.

The wholly numeric `50/100` exclusion is a safe narrowing of the explicit-pair refusal. The new normalization restricts each repaired field to a standalone descriptive level-list sentence and leaves same-sentence price comparisons/advice unchanged. I inspected the new negative and positive tests. This fixes the retained one-sentence failure, but the boundary is per sentence rather than per answer.

## Blocker: comparison in a following sentence can survive normalization

For a selected setup whose entry is 100 with unconfirmed price currency, consider:

```text
De instap (€100) is opgeslagen. De koers van €80 ligt daaronder.
```

The first sentence matches the new descriptive-list grammar and its `€` is removed. The second sentence still asserts a market-versus-entry relation, although the entry unit is unknown. `_price_relation_claim_supported` returns `True` when no available typed comparison exists; with unconfirmed strategy price currency, the comparator cannot establish that relation. Its relation regex also does not bind `daaronder` to the entry. A completed quote read can support the €80 quote without proving the relation. Thus the repair can turn an originally rejected answer into one that retains an unsupported comparison. Add an end-to-end negative with a completed quote read and require the *entire answer* to be free of unverified level/quote relations or advice before repairing a unit, while retaining legitimate separate cash/quote facts.

This finding is based on source-path analysis; I did not run the backend test environment. Build's reported 298 focused passes and retained replay do not cover the separate-sentence case. Full backend/provider/live QA remain separate acceptance evidence.
