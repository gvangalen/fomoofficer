# Architecture review — c957df05268b007142f19bed04dec0e35da05e73

Read-only review of the incremental delta from `3fa3cf07f7adce16ff6b48961874a27b39463e1c` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. No provider, production, or protected fixture checks.

## Blocker: a relation in the next sentence survives field-list normalization

The new repair eligibility checks only the sentence containing a parenthesized saved level. Consider `De instap (€100) is opgeslagen. De koers is €80 en ligt onder de instap.` The first sentence matches the isolated descriptive-list grammar and becomes `De instap (100) is opgeslagen.` The second sentence still asserts a market-to-entry relation, although the strategy's price currency is unconfirmed. `_price_relation_claim_supported` rejects explicit units attached to saved levels, but the normalized answer no longer has one; its comparison check returns `True` when `_current_plan_price_comparisons` has no available comparison. Thus the repair can make the complete unsupported answer look acceptable across sentence boundaries.

Require the *whole answer* to have no quote/entry, stop, or target relation before this normalization, or reject any such relation when the saved level's unit is unconfirmed. Add a two-sentence negative regression. The existing per-sentence positives, parent/market/value checks, quoted-data boundaries, and normal post-repair guards are useful but do not close this path.

The new numeric-ratio exception safely prevents `50/100` score notation from being treated as an instrument while continuing to reject alphanumeric slash pairs such as `SOL/1INCH`. The parent's focused run reports 298 passing tests. Earlier failed QA evidence remains pending a corrected source and fresh full gates/live retest.
