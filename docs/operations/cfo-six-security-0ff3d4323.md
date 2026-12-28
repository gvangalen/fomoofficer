# Security and structural source review — 0ff3d4323

**Pin:** `0ff3d4323e73956f36122a2779ceed62d0ee3d34`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-paper-certificate-release/fomoofficer`. Read-only incremental review against the earlier `180cb0c27502b7519d5a1df56d1f76bd32b56d61` NOT CLEARED pin. This is source review, not final backend/worker/provider/live acceptance.

## Verdict: scoped source clearance

The new `_account_paper_snapshot_amounts` extracts the existing whole-account renderer's positive Paper and money conditions into one helper. The renderer now calls that helper, and the final child-membership conflict check calls the same helper for every completed account portfolio before using `_account_held_plan_parent`. A legacy `environment=None` can therefore participate only when the snapshot has the existing positive Paper evidence: available Paper portfolio valuation scope, nonempty all-Paper bot list, EUR account currency, no broker holdings, finite nonnegative total/cash/position/cost amounts, and total equal to cash plus position value within €0.01. `_account_snapshot_facts` normalizes this same proven representation to Paper for coherence across repeated snapshots, ignoring only read-at variants. Explicit Live, unknown environment, mixed/unknown bot modes, unavailable valuation, or inconsistent account amounts do not pass.

The extracted renderer conditions are materially equivalent to the prior inline checks for a successful Paper account answer. The added final conflict check still requires the separate held-parent certificate from complete owner inventory and full Paper account; a later bot/status read cannot itself select a parent. Supplied complete `linked_bots` remains an absence claim; a missing legacy child list stays unknown. The tests cover six extra bot/status variants under the proved legacy Paper parent and four invalid-snapshot variants. I found no new selector, auth, action, storage, or source-reading authority in this delta.

**My exact-pin validation:** 226 passed across `test_cfo_account_sibling_reads.py`, `test_cfo_account_held_plan_context.py`, `test_cfo_exact_pair_zero_position.py`, and `test_cfo_owner_inventory_coverage.py`. Build's overlapping account/broad counts and all later backend/worker/provider results are separate evidence.

## Structural conclusion

The prior defect came from different definitions of a valid Paper snapshot at rendering and child-graph validation. Both now consume one positive certificate; the child check cannot lag behind the renderer on legacy `None` snapshots. Full-account coherence and the independently proved held parent remain prerequisites. This closes the measured bypass without turning `None` itself into proof of Paper ownership. It does not establish general CFO quality or live behavior.
