# Security source review — 07d6ab8b9dce862649038626cb3a856b1aff4090

**Verdict: NOT CLEARED (one provenance blocker).** Read-only review of the clean `c83214ef797af0ef360a0ec39f47be46fde172f0..07d6ab8b9dce862649038626cb3a856b1aff4090` delta in `/Users/gvangalen/.codex/worktrees/cfo-position-instrument-clock-repair/fomoofficer`. `git diff --check` was clean. I ran 50 public `factual_value_cost` tests (`50 passed`) and one direct public-fixture adversarial invocation. Build reports 2,600 focused passes across 11 modules; I did not independently verify that total. This review is not provider, protected QA, deployment, or live acceptance.

## Blocker: duplicate bot ID in prior full Paper snapshot is accepted

`backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1152-1177` now obtains a prior full inventory and verifies exact old/current pair, quote, and market. This closes the c832 cross-quote issue. However, it calls `_paper_inventory_parent(prior_evidence, [candidate], ...)` with a **one-bot list**, so `_paper_inventory_parent`'s new whole-account bot-ID uniqueness test only sees that candidate. The earlier completed `read_portfolio` snapshot itself is never checked for a second bot with the same ID under a different parent. The loop filters on `candidate.setup_id == parent[0]`, so a conflicting same-ID bot under another setup is skipped.

Direct reproduction with `_position_value_cost_context()` from public tests: keep the valid prior SOL bot `bot_id=7, setup_id=9`, append a second prior Paper bot with the same `bot_id=7` but `setup_id=10, symbol='BTC'` to the prior completed portfolio snapshot, and leave the current owner inventory/current portfolio untouched. `render_verified_portfolio_value_cost_read(...)` still returns a completed answer naming the SOL bot and its €8 last-calculated value and €10 registered cost for “die positie”. A prior snapshot with duplicate bot identity should not authorize an anaphoric bot binding. The same issue exists if the duplicate prior row has the same parent and bot ID: the set of collected prior tuples collapses duplicates.

Required boundary: before selecting a held prior bot, require every relevant completed prior Paper account snapshot to have unique positive integer bot IDs across **all** its bots and coherent bot identity where repeated. Reject duplicate IDs, including different parents; then perform the existing exact old/current instrument proof. Add public tests for duplicate prior BID under another parent and duplicate same-parent BID. Do not select one candidate to hide a conflicting prior row.

## Other examined changes

- Exact instrument continuity is now proved by prior complete owner inventory and fresh current inventory: supplied prior quote/pair/market conflicts or a missing prior inventory fail closed. Current account-wide duplicate BID is also rejected before parent selection, and the renderer separately insists on one current BID. I found no further cross-quote or owner bypass in those checks.
- `portfolio_value_cost_read_question` moved to a shared pure predicate and is used by the real turn-contract builder to carry the already verified prior setup ID. It does not add a tool, execution route, owner override, or authorization. The minimal read still requires same owner, conversation, completed immediate predecessor, a unique current target, Paper valuation, and source/entity/price/turn post-checks.
- Selected bot value wording now says “last calculated”; the answer separately prints `valuation_as_of` if parsed and `read_at`, otherwise states the valuation moment is unknown. This avoids presenting a read clock as a price clock. No source-time gate was relaxed.

No product edits, protected fixtures, secrets, production calls, or provider calls were made.
