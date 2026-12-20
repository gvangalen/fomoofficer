# Security and structural source review — f7bf027e2

**Pin:** `f7bf027e2d58aec00a92545efa5ebbfec8c7a583`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-pair-zero-release/fomoofficer`. Read-only incremental review against previously cleared `db51f1868d99a3210d0d22adef066a0a2be1524a`. This is source review, not provider, full backend, or live acceptance.

## Verdict: scoped source clearance

The new ordinary recovery path recognizes a bot for an explicitly requested positive asset/quote pair only after finding a unique completed owner setup in that exact pair. It still checks complete inventory coverage, the selected setup/strategy/bot IDs, full Paper portfolio snapshots, and unique typed bot IDs before narrowing the portfolio to the selected setup. A base-asset sibling quote no longer forces a false ambiguity. An implicit pair still uses the stricter owner-wide bot uniqueness rule.

`_selected_setup_sources_match` now projects real completed rows to the positive requested pair before checking plan, score, and quote coherence. It also examines unprojected observations of the **same** setup, strategy, or bot identity so a conflicting sibling-quote read cannot disappear behind that projection. The existing final `current_owner_source_conflicts` and answer verifiers remain active. The change does not add a read, authorization, action, persistence, or market inference path.

I inspected and ran the new four crypto-direction positive cases (BTC and SOL, EUR and USDT), five negative ambiguity/foreign-ID cases, and the canonical AAPL/USD zero-position case. In my own public probes, a duplicate bot ID on another asset, another setup, or another quote was refused by ordinary recovery and the shared source-conflict graph; two bots under the selected setup were also refused. A supplied wrong `price_quote_currency` on the selected portfolio bot made the ordinary selector alone return a candidate, but the complete `_minimal_read_answer` rejected the join with `current_owner_sources_conflict` and returned a targeted clarification without naming the bot. This confirms the final guard remains essential; the selector result alone must never be treated as an answer certificate.

**My exact-pin validation:** 241 passed across `test_cfo_exact_pair_zero_position.py`, `test_cfo_ordinary_source_recovery.py`, and `test_cfo_owner_inventory_coverage.py`. Build's 639 broad tests and any later provider/full backend/worker evidence are separate measurements.

## Structural conclusion

The selected pair is a filter over completed owner evidence, not a source of bot identity. Full inventory and account observations still prove parent and actor uniqueness; the pair filter is applied only after the explicit question scope is verified. Raw same-ID checks and final shared source-conflict validation preserve contradictions that a pair projection would otherwise hide. This repairs the measured zero-position sibling-pair ambiguity within the bounded recovery path. It does not prove that every natural-language CFO question is correctly routed or that the live deployment passes independent QA.
