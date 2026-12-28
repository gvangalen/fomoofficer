# Security and structural source review — 47971f77d

**Pin:** `47971f77da198ba8f213548b8f46139c391dd47c`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-account-release/fomoofficer`. Read-only incremental review against previously cleared `9b7c2f81f2fec86ee4a10a8f533456259fead130`. This is source review, not final backend, worker, provider, or live QA acceptance.

## Verdict: scoped source clearance

The only product change narrows the dependent direct reads inside `_account_inventory_read_state` to the setup, strategy, and bot IDs of the held Paper parent already selected by `_account_held_plan_parent` from complete owner inventory and the full Paper account. A sibling ETH/USDT direct read can therefore coexist with the held ETH/EUR plan. Every completed observation carrying the selected ID remains in its corresponding list and must pass the existing typed setup/strategy/bot, instrument, configuration, parent, and mode checks. The standalone `_selected_setup_sources_match` is unchanged and remains strict for its own callers.

I inspected the public synthetic account trace and its new full-controller test: the selected held EUR parent keeps the account totals (€498 / €490 / €8 / €10), stored 90–100 band, 50 score, and separate hold state, without importing the USDT sibling. Eight negative cases cover another held position, altered selected parent/configuration, foreign or unknown nested child, duplicate actor, incomplete inventory, and Live contamination. A repeated direct selected-bot mode contradiction still reaches `current_owner_sources_conflict` in the final answer. In my own pure checks, changing a selected setup ID to a numerically equal float, changing selected strategy or bot ID to an equal float, or changing the selected market/parent makes the full-plan flag false. Distinct sibling IDs are ignored by this dependent-read function, as intended; the original owner-wide parent and source-conflict checks remain outside it.

The change does not add a read, owner lookup, action capability, auth change, storage contract, or unverified market inference. I found no separate Security or structural blocker in the delta.

**My exact-pin validation:** 199 passed across `test_cfo_account_sibling_reads.py`, `test_cfo_account_held_plan_context.py`, and `test_cfo_owner_inventory_coverage.py`. Build's broader 708 tests and the prior 9b provider run are separate evidence and not my measurements. The 9b content verdict cannot be transferred to this pin.

## Structural conclusion

The function now evaluates dependent rows for the already proven actor rather than treating every account-wide direct read as if it must describe that actor. Parent selection remains owner-wide and precedes this narrowing; later observations with the same selected ID remain obligations, not optional context. This fixes the measured sibling-read ambiguity while keeping account totals and Paper/Live boundaries separate. It does not prove universal CFO answer quality or live behavior.
