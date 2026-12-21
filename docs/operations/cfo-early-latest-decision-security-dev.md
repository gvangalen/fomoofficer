# Interim Security repro: early latest-decision return

Read-only in-memory review of dirty `/Users/gvangalen/.codex/worktrees/cfo-unique-held-inventory/fomoofficer`, HEAD `514329a9cb9d2835c5624bc651249e2b584fdf98` plus uncommitted changes on 2026-12-20. No source edits, DB, HTTP, provider or protected QA calls. Public fixture: local provider100 journey `shared_owner_missing_visible_score_baseline` first turn, whose trace includes completed SOL bot11130 latest decision and an incidental Paper fill.

## P2: raw same-bot conflict is bypassed

Append to that trace (1) completed complete owner inventory setup30 SOL/EUR with linked bot11130/strategy40, and (2) completed read_bot_status bot11130 SOL/USDT, market2, same decision ID3146 with action hold. The original history says bot11130 SOL/EUR, decision ID3146, action buy. `current_owner_source_conflicts(current, question='Wat was het laatste besluit van bot 11130? Lees alleen.')` returns `{'saved_decision_state','child_direct_instrument'}`. `_minimal_read_answer` nevertheless returns **completed/factual_bot_decision**, saying the bot decided to buy and its fixed pair is SOL/EUR. The early branch around `finn_v2_run_service.py:2192–2252` checks time/entity/profile/price/amount/currency/turn contract but omits the raw owner conflict guard before returning. Typed latest decision cannot override a contradictory same-ID current owner read.

## P2: mixed question is marked complete with decision only

With the unmodified public trace and targetless contract, ask `Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen.` or `Wat was het laatste besluit van bot 11130 en wat betekent dat voor mijn portefeuille en risicoprofiel? Lees alleen.` `coach_evidence_plan(..., named_asset_count=0, read_only=True)` returns None for both. `_minimal_read_answer` returns **completed/factual_bot_decision** and only the latest bot decision; it says nothing about cash, portfolio or profile. `turn_contract_gap` cannot establish requested field coverage when the contract has no coach plan. This branch needs a closed decision-only request proof or independent coverage of extra domains before completion.

These are concrete local-controller source defects. The dirty tree is not source-cleared and no runtime/live acceptance follows.

## Rolling dirty-source retest after correction

I reran the exact public SOL11130 conflict injection. `current_owner_source_conflicts` still returns `child_direct_instrument` and `saved_decision_state`; `_minimal_read_answer` now returns `clarification_required/current_owner_sources_conflict`, not completed. The unchanged consistent SOL decision-only control still returns completed factual bot decision.

The two mixed questions about cash and portfolio/risk profile now return `clarification_required/source_moment_conflicts_with_source`, not completed decision-only. The new single-bot early predicate is a fullmatch of the narrow decision-only question, with additional domain exclusions; it cannot consume those mixed questions. This closes the two measured premature-completion P2s in current dirty source. The directed fallback's wording/coverage is a separate QA concern, not a Security clearance of answer quality.

I also checked the legacy two-pair binder→execution seam. A two-pair question may leave an `asset='BTC'` selector at the binder, but `_dispatch_tool(read_review_history)` recomputes two positive bot IDs from the actual message, strips singular bot/pair/quote/market, suppresses feed selection, and calls the owner review adapter with `asset=None`. Public seam test with ETH bot 11115, BTC bot 11117, stale feed card and two BTC pairs passed. `test_cfo_shared_owner_remaining_context.py` independently ran **13 passed** on this current dirty source. Final immutable-pin review remains required.
