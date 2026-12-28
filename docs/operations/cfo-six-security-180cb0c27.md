# Security and structural source review — 180cb0c27

**Pin:** `180cb0c27502b7519d5a1df56d1f76bd32b56d61`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-account-child-release/fomoofficer`. Read-only incremental review against previously cleared `47971f77da198ba8f213548b8f46139c391dd47c`. This is source review, not provider or live acceptance.

## Verdict: scoped source clearance

The new check runs in the final shared `current_owner_source_conflicts` boundary. For an account-wide Paper coaching question, it uses the existing `_account_held_plan_parent` certificate from completed whole-account portfolios and complete owner inventory, then checks only direct `read_linked_bot` and parent-bearing `read_bot_status` observations under that proved held setup. A complete inventory's supplied `linked_bots` list is treated as an absence claim: a positive typed bot ID must be listed. Missing legacy child lists remain unknown, and a bot under a different setup cannot select the held parent merely by appearing in a later read. For explicit pair questions the existing positive question projection still narrows unrelated sibling quotes before this check.

The new public tests cover unlisted bot 999 under the held setup with matching, sibling, or unknown strategy ID; status with and without a supplied parent; omitted legacy child list; sibling read order; and an unlisted bot under a zero-position sibling. I independently checked the explicit BTC/USDT zero-position fixture with an extra unlisted BTC/EUR sibling bot: `current_owner_source_conflicts` remained empty and `_minimal_read_answer` completed the USDT answer. An unlisted child under the held account parent does produce `direct_bot_absent_from_inventory` and the final controller clarifies. The parent proof is not minted by the new direct observation.

No new tool, owner lookup, action capability, auth, schema, or stored state was added. The new check only adds a possible conflict; it cannot make an unproved join pass. I found no separate Security or structural blocker in this delta.

**My exact-pin validation:** 215 passed across `test_cfo_account_sibling_reads.py`, `test_cfo_account_held_plan_context.py`, `test_cfo_exact_pair_zero_position.py`, and `test_cfo_owner_inventory_coverage.py`. Build's overlapping 818 broad tests, prior backend/worker results, and any later provider/content verdict are separate evidence.

## Structural conclusion

The change closes an edge missing from the held-parent graph: complete child membership now constrains later direct bot and status reads even when those reads use an ID other than the selected held bot. It does so after the owner-wide parent certificate and within the existing final conflict boundary. Legacy absence is not promoted to a claim, and the zero-position sibling remains outside an account-held answer's child scope. The source certificate is narrower and safer; it does not prove general CFO quality or live behavior.
