# Read-only invariant probe — partial current owner identity without score

Worktree: dirty `/Users/gvangalen/.codex/worktrees/cfo-unique-held-inventory/fomoofficer`, based on `514329a9cb9d2835c5624bc651249e2b584fdf98`. Used only the local public synthetic provider100 AAPL/1 trace and in-memory copies. No source edits, provider, HTTP, production, protected fixtures or DB writes. This is not a pinned source verdict.

## Measurement

The AAPL/1 trace has four coherent completed owner reads for setup 23756 (AAPL/USD), strategy 17210, Paper bot 11109, and complete owner inventory. I reconstructed its empty-target coach contract and used a truthful visible partial answer naming that setup, pair and bot while stating that score and quote were unavailable. Results:

| In-memory read change | `ordinary_coach_recovery_subject` | `verified_partial_coach_subject` |
| --- | --- | --- |
| None | AAPL setup 23756 | Owner 3298, AAPL/USD, bot 11109 |
| Only market quote unavailable | AAPL setup 23756 | Same identity |
| Only score unavailable | None | None |
| Only profile unavailable | AAPL setup 23756 | Same identity |
| Score and quote unavailable | None | None |
| Score, quote and profile unavailable | None | None |

I changed only score/quote/profile read availability and values in each copy. Parent setup, strategy, inventory, bot, owner, pair and visible name/pair were unchanged. The ordinary coach helper's unconditional `verified_coach_benchmark(...) is None: return None` is the immediate source of identity loss. A partial response that honestly lacks current score can therefore fail to persist the independently proven AAPL subject, allowing an assetless follow-up to fall back to a later global setup read, as the frozen local provider100 trace already did with ETH/EUR.

Negative controls: removing the AAPL owner parent from complete inventories still yields no subject; a BTC question without an explicit crypto quote and with no selected target still yields no targetless subject. These boundaries should remain.

## Correction boundary

Separate the **minimal current owner-parent identity certificate** from the full coach answer certificate. The identity certificate may use only exact owner, current direct setup/strategy/bot relation, complete coherent inventory, catalog pair/market and visible setup/pair focus. It must not assert a score, price, suitability, buy/wait decision, fill, historical pair or action. The existing full score/coverage/source gates must remain on answer generation. On an immediate owner/conversation-bound assetless follow-up, use the persisted identity solely to reread fresh plan/score/bot sources; an explicit other asset, pair, bot or plan overrides it. Missing/conflicting owner parent, stock quote ambiguity, unsupported crypto quote, changed linkage and incomplete inventory stay unresolved.

This test is diagnostic. The evolving patch's 45 targeted public tests passed in my earlier review, but they do not cover score-unavailable identity continuity. A clean successor needs a regression that runs the truthful partial through persisted subject and a follow-up despite a same-owner ETH global setup.
