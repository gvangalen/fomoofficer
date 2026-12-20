# Security source review — f87f9c23189e339fc178b9a4a371fa76bfdd74c0

**Verdict: NOT CLEARED — P2 repeated-inventory configuration conflict.** This is read-only source review of the clean `f135911837da66fba45b792d5467c221116faece` → `f87f9c23189e339fc178b9a4a371fa76bfdd74c0` delta in `/Users/gvangalen/.codex/worktrees/cfo-known-context-complete-source-graph/fomoofficer`. No source edits, protected QA, provider, broker or production calls.

The new graph check binds direct setup and strategy observations to inventory parent IDs, supplied instrument fields and selected configuration. The generic bot ambiguity check prevents a different completion path from choosing one of several same-parent Paper bots; it keeps a narrow exception for an immediate, owner/conversation-verified previous parent with one actually observed bot. These are read-only and add no action authority.

The remaining gap is that repeated complete inventory views for the same setup are collapsed into `parents={setup_id: row}` before comparing saved configuration. The existing `_inventory_projection_conflicts` compares identity and benchmark bounds but not calendar/description/other setup conditions. A conflicting earlier view is overwritten by the last view; a direct setup matching only that last view appears coherent.

Public reproduction: load `cfo_generic_owner_covering_read_context.json`; leave the second exact-AAPL inventory and both direct active setups unchanged; set only the first unfiltered inventory's AAPL `dca_day` from `None` to `6`. `current_owner_source_conflicts(rows, question=f['question'])` returns an empty set. These are two completed owner snapshots with different saved plan rules, so a current plan/bot answer must not use either as settled configuration. Compare all relevant repeated inventory rows (including saved conditions) before selecting any parent for direct-node validation; allow a partial question when they differ.

The parent agent accepted this finding and assigned a separate correction. This source report is not a full backend/provider/live QA verdict.
