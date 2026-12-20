# Security source review — 7889e8b2620280d0ce0d4840db72d7b11cd13565

**Verdict: NOT CLEARED (two remaining inventory-coherence blockers).** Read-only review of clean `04e2e3f2e3568fc6f4a0225e754f40ed4493248e..7889e8b2620280d0ce0d4840db72d7b11cd13565` in `/Users/gvangalen/.codex/worktrees/cfo-exact-pair-parent-uniqueness/fomoofficer`. `git diff --check` was clean. I ran 66 public `test_cfo_plan_source_resolution.py` tests; all passed. Build separately reports 950 targeted passes; I did not verify that count. No repository edits, runtime/DB writes, provider, protected QA or production calls.

## The original three 04e blockers are closed

I independently replayed each prior public-fixture reproducer against 7889: two owned same-pair setups with one active read now produce `unresolved_subject`; a legacy prior subject with a completed conflicting old pair/market now produces `unresolved_subject`; and a linked inventory strategy with wrong supplied `setup_id` now produces `unresolved_subject`. The new exact-pair helper requires a complete count-consistent covering inventory and one matching pair parent. The prior-row checks reject present instrument contradiction instead of falling back to the current child. Linked strategy optional parent/instrument fields are now checked before bot focus.

## Blocker 1: selected setup ID is duplicated under another pair

`finn_v2_guided_read_scope.py`, `_unique_pair_inventory_parent`, checks exactly one row for the requested pair, but does not check that this row's `setup_id` is unique across **all** rows of the complete covering inventory. Public reproduction: a complete SOL inventory contains `SOL/EUR` SID9/name `Eigen plan` and `SOL/USDT` also SID9/name `USDT alias`; the only completed active setup read is EUR SID9. For `Ik bedoel mijn SOL/EUR-plan. Wat is nu de eerste controle?`, resolver returns `unique_current_parent` SID9, renders the EUR condition, and `verified_plan_source_subject` persists `subject_kind='saved_plan'` with ambiguous SID9. `_unique_plan_inventory_child` returns `None`, which prevents a bot certificate but not the ambiguous plan certificate.

Require the selected positive integer setup ID exactly once across each complete relevant inventory, with consistent ID→name/asset/pair/quote/market mapping across inventories. A database PK may prevent normal duplication, but a malformed completed source must not mint a conversational subject.

## Blocker 2: contradictory timeframe subset is skipped

The helper skips every inventory whose `timeframe_filter` is non-null. A filtered inventory must not alone prove pair uniqueness, but its **present** rows can contradict a covering inventory. Public reproduction: complete unfiltered SOL/EUR inventory contains SID9 only; add a second completed, complete `timeframe_filter='4H'` inventory containing a distinct SID10 SOL/EUR plan. The exact-pair resolver still returns `unique_current_parent` SID9. This was also identified independently by Architecture. Require every relevant completed filtered projection to be consistent with the accepted covering set and with its declared filters; a contradictory member or same-ID remap must block source authority. It need not make a filtered projection sufficient on its own.

## Other reviewed boundaries

- The selected name/ID/market and optional child fields are strictly typed at the new proof points. A first-check question alone does not grant action or change execution permissions. The existing read/evaluate, proposal exclusion, source-time/entity/price/turn guards remain.
- Legacy `read_linked_bot` null instrument fields are treated as absent rather than as evidence of a conflicting market, while explicit non-null conflict is rejected. This matches the bounded legacy read shape.
- The current source path still derives a subject from completed owner reads, not from answer prose or last tool order. The remaining blockers concern whether those completed inventory rows jointly prove a unique owner parent.

This source review is not backend/provider/live acceptance.
