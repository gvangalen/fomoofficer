# Read-only Security and structural review: 51c41a358e5a8c824f75c1734e385de9e1a6708e

Verdict: **NOT CLEARED** for the explicit-pair parent-selection change. This is a source review, not provider, CI, deployment or live QA acceptance.

Scope: clean pinned worktree `/Users/gvangalen/.codex/worktrees/cfo-explicit-pair-source-coherence/fomoofficer`, delta from frozen be49. I inspected the changed selector, its actual FrontDoor → ReadExecutor call chain, the existing owner inventory/parent certificate, and the changed tests. I ran three relevant public modules in the compatible local venv: **116 passed**. The author reports 604 tests; I did not repeat that suite. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## Blocker: malformed second same-pair Paper bot makes the first appear unique

The new `read_subject_only=True` route collects all same-asset portfolio candidates, but checks each candidate's `position_qty` and skips malformed quantities **before** its `len(proved) == 1` uniqueness check. A malformed second actor remains an owner Paper bot for the user's exact pair, and its malformed amount does not establish that the user meant the first actor.

Public in-memory repro using `parent_reads()` with a complete BTC/EUR inventory and `paper_bot_portfolio_valuation` coverage: bot 31 / setup 77, positive quantity; bot 32 / setup 78, also BTC/EUR with valid distinct parent/child IDs, but `position_qty='NaN'`. The question `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.` returns the target `{setup_id:77, bot_id:31}` from `position_plan_inventory_target(..., read_subject_only=True)`. Keeping every other fact fixed and setting bot 32's quantity to `None`, `0`, or `0.2` returns `None`. Thus invalid input excludes the competing actor and grants one parent's read authority. Count exact-pair actors before deciding a unique read subject, and reject malformed same-pair observations rather than using them as absence evidence. The complete owner inventory and fresh market certificate still need to validate the selected parent.

## Previous blockers and preserved boundaries

The be49 production-routing blocker is repaired: the explicit-pair ReadExecutor branch now calls `position_plan_inventory_target(..., read_subject_only=True)`. A public actual ReadExecutor test proves absent/zero quantity can bind the verified current BTC/EUR parent without a holding assertion. The contradictory `symbol='BTC/USDT'` and `pair='BTC/EUR'` read target is rejected. The opt-in is gated by a server-derived current-position request, a positive exact user pair matching `named_personal_pair`, no feed-selected parent, complete filtered owner inventory, a fresh catalog instrument, distinct positive owner bot IDs, Paper mode, and `_paper_inventory_parent` graph proof. The implicit selector and old direct callers retain positive finite held quantity. These checks do not close the ambiguity above.

The change adds no auth or action capability. The same-event conflict boundary is unchanged by this delta. Source review cannot certify all runtime answers or live behavior.
