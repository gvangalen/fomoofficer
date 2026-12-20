# Architecture review — 7889e8b2620280d0ce0d4840db72d7b11cd13565

## Scope

Read-only review of the clean pinned application delta from `04e2e3f2e3568fc6f4a0225e754f40ed4493248e`, centered on `_unique_pair_inventory_parent`, `resolve_current_plan_sources`, prior instrument checks and child identity. I inspected the new tests and used a pure local source resolver repro; no shared runtime, database, provider, protected fixture or product edit. This is source review, not runtime acceptance.

## Original blocker closed

The new first-check path no longer treats a single completed `read_active_setup` as proof that an exact pair identifies one plan. `_unique_pair_inventory_parent` demands a complete, count-consistent owner inventory covering the pair and exactly one same-pair row, then the direct setup read must match that row's ID, name, pair, quote and market. A same-pair second plan in that covering inventory now refuses selection. The new tests cover absent, partial, malformed, timeframe-only and contradictory same-filter inventories.

The prior owner subject is also compared with actual previous completed instrument-bearing rows, so an older certificate without pair fields cannot overrule a previously read different pair. Inventory-linked strategy child metadata is checked against the parent as well as linked bot metadata. These changes do not use model prose as identity proof.

## Remaining blocker: a filtered conflicting source is ignored

`_unique_pair_inventory_parent` skips every inventory with `timeframe_filter != None`. That is correct for **proving uniqueness** of a pair, but a completed timeframe-filtered inventory can still **contradict** the covering inventory. The later `inventory_groups` comparison in `resolve_current_plan_sources` groups reads by their exact filter tuple, so it also misses a cross-filter contradiction.

Concrete pure repro on this pin: a complete unfiltered BTC/EUR inventory contains setup **9**; an additional complete 4H inventory in the same turn contains setup **10** on BTC/EUR; the direct setup read is setup 9. `Ik bedoel mijn BTC/EUR-plan. Wat is nu de eerste controle?` returns `unique_current_parent` for setup 9 with `conflicts=()`. The filtered read cannot establish that setup 10 is the only plan, but it does show that the supposed global singleton is inconsistent with another completed owner read. A typed answer and durable focus must not silently choose setup 9 from these sources.

Keep the covering inventory as the only uniqueness authority, then check every relevant completed filtered inventory against its projection. A complete timeframe subset for that asset/pair must contain the same parent if that parent has that timeframe, and must not contain a distinct same-pair ID or changed identity fields. Contradictions should yield a source conflict or unresolved subject. Do not select the filtered row as the replacement parent. Add a negative controller/focus test with the cross-filter 9-versus-10 case and a positive coherent 4H repeat.

## Outcome

**NOT CLEARED** until relevant cross-filter inventory contradictions are checked. The earlier model-selected singleton blocker is closed; the prior-instrument and linked-strategy corrections have no additional scoped architectural blocker. Full backend/provider and independent QA remain separate gates.
