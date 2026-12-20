# Read-only Architecture review — dirty complete-source-graph branch

## Scope
Reviewed the four-file dirty delta in `/Users/gvangalen/.codex/worktrees/cfo-known-context-complete-source-graph/fomoofficer` against clean f13591183. Inspected shared current-source conflicts, the final `_minimal_read_answer` path, generic bot selection and new public controller tests. No repository edits, provider, protected or production actions.

## Blocker
`current_owner_source_conflicts` in `finn_v2_guided_read_scope.py` builds `owner_parent_ids` and the direct-node `parents`/`strategy_parents` maps from every completed `read_saved_setup_inventory` row without requiring `complete=True`, valid `setup_count`, or a coherent covering projection. An incomplete extra inventory can list setup ID 999 while a valid complete owner-wide inventory excludes it. If `read_active_setup` is 999, `sid in owner_parent_ids` suppresses `direct_setup_absent_from_inventory`; the later parent map can also attach the direct read to that incomplete row. `_inventory_projection_conflicts` labels the incomplete row `shape`, which this final boundary intentionally discards. That lets an incomplete observation defeat a complete absence claim and leaves another completing renderer able to use the direct plan.

Minimal source correction: derive positive parent/strategy membership only from complete, internally coherent relevant collections, and compare direct nodes against complete covering absence separately. An incomplete projection is unknown; it cannot prove the direct parent exists or erase a complete covering contradiction. Add a full-controller regression with valid complete inventory lacking 999, a second incomplete inventory containing 999, and direct `read_active_setup.setup_id=999`; preserve the existing no-inventory legacy path as unknown, not as a fabricated conflict.

## Other boundaries
The generic bot-choice finalizer reaches all four outer `_minimal_read_answer` returns. It counts current Paper actor IDs before a model-selected setup can make a generic `mijn bot` look unique; a verified immediate parent with one independently proved own bot stays usable. The direct setup/strategy comparison reuses the saved configuration comparator and is structurally in the right final boundary once inventory authority is corrected. These are source observations, not runtime acceptance.

## Validation limit
Build's targeted run was active during review. I did not repeat tests. Full backend/provider/worker, Security and independent QA remain separate gates.
