# Security and structural source review — 46365671a

**Pin:** `46365671a46cb32e436da88689edab060034006d`, clean worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-ledger-clock/fomoofficer`. Read-only incremental review against `d40a0ed03a8cdb7a821113a89815c98392edac40`. This is source review, not provider/live acceptance.

## Verdict: NOT CLEARED — P2 execution-clock wording bypass

The one-token `Paper-ledger` addition correctly rejects the exact retained provider answer. I verified the actual captured `historical_link_current_value_first_turn/1` answer against its five source rows: `current_source_moments_supported` now returns `False` with `bot_decision_clock_mismatch`. The typed canonical Paper event accepts equivalent UTC and CET source instants and remains separately bound to the fill; the new tests confirm that path.

The new guard still depends on a narrow noun spelling. Replacing only `de Paper-ledger registreert een aankoop` in that same captured answer with the natural equivalent `de Paperboekhouding registreert een aankoop` leaves the false `10:09:17 UTC` unchanged; `current_source_moments_supported` returns `True` with no diagnostics, although the fill's `executed_at` is `09:09:17+00:00`. Replacing it with `de transactie werd uitgevoerd` also returns `True`. Both clauses remain after the semicolon split, bypass `_paper_fill_clock_clause` because they are free prose, and lack the exact `Paper-ledger`/`Paper-aankoop`/`uitvoering` marker. This is the same execution-clock claim family as the reported live-like failure, not a separate topic.

A bounded correction should verify or reject every free Paper fill/execution-clock clause using the owner-bound fill clock, or route such prose through the already typed event renderer. It must keep decision, order-record, portfolio-read, and valuation clocks distinct and preserve the canonical typed UTC/CET positives. A further single-token synonym would leave the same structural problem. The failed captured answer and both lexical counterexamples should be retained as red regressions before the next pin.

**My exact-pin validation:** 83 targeted tests passed across `test_cfo_parent_identity_and_fill_clocks.py`, `test_cfo_public_wrong_zone_answers.py`, and `test_cfo_partial_context_boundaries.py`. These tests do not cover the equivalent free-prose bypass above. No auth, action, ownership, or storage code changed in this delta. The limited scope of the product edit does not by itself make the source-clock contract safe.

## Structural conclusion

The final clock check still routes by wording rather than by a complete claim-to-source obligation. It catches the known wording and then recovers a useful typed answer, but a near-equivalent description of the same ledger purchase can borrow CET wall time and relabel it UTC. Source clearance should wait for a bounded event-clock contract that covers the measured family and retains the existing typed repair path. Earlier d40 scoped source clearance and its failed provider content verdict remain separate evidence.
