# Read-only Security and structural diagnosis — local provider100 subject drift

## Evidence and scope

Reviewed the public synthetic local-provider artifact `/tmp/cfo-context-parity-provider-full100-514329a9c.json` for `shared_owner_aapl_choice_continuation` (three turns) and the evolving isolated changes in `/Users/gvangalen/.codex/worktrees/cfo-unique-held-inventory/fomoofficer`, based on frozen `514329a9cb9d2835c5624bc651249e2b584fdf98`. No production, protected QA, provider rerun, HTTP/DB writes or source edits. This is diagnostic feedback on a dirty worktree, not source clearance or a live verdict.

## Measured failure chain

Turn 1 asks about Apple and Paper bot 11109. Four completed owner-read calls consistently contain AAPL/USD setup 23756, strategy 17210, score 50, bot 11109, and a complete global setup inventory of three parents plus consistent AAPL subsets. The delivered answer is a clarification, but visibly names the AAPL plan, AAPL/USD pair, 61–75 band and bot 11109. The reported contract target list is empty; the existing targetless proof handled only an explicit pair and therefore did not persist the verified AAPL subject.

Turn 2 is assetless: `En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone?` Its first `get_current_asset_scores(asset=None)` response still includes AAPL, but a later `get_saved_setup(asset=None)` selects unrelated ETH/EUR setup 23758. The completed answer promotes that later setup to the user's plan, with ETH/EUR band 0–100. Turn 3 then inherits ETH. This is subject-selection drift, not an absence of AAPL evidence or an execution failure.

Using the exact public synthetic first-turn trace and a reconstructed empty-target coach contract, I independently called the dirty `ordinary_coach_recovery_subject`: it returns **AAPL setup 23756**. `verified_partial_coach_subject` then returns an owner-3298, AAPL/USD, setup-23756, bot-11109 identity certificate. Negated Apple, another Apple plan, and two-asset variants returned no certificate in my in-memory probes. This is a plausible corrective path; actual persisted-contract wiring and follow-up behavior still require pinned end-to-end testing.

## Boundary assessment of evolving changes

The new targetless stock/ETF branch uses the catalog's canonical quote only to validate a uniquely named current owner parent from complete coherent inventory and completed active setup rows. It must not infer the quote from page state, the model's last read or a free answer. The resulting partial subject may carry **identity only**; the next turn must reread the same owner's current setup, strategy, score and bot. An explicit asset/pair/plan/bot correction must override that prior subject. If the owner inventory has multiple eligible same-asset parents, the source must clarify rather than choose latest/global.

The unique held-position change selects a positive Paper position while ignoring zero-position siblings **only after** a complete Paper portfolio scope is available, all relevant quantities are finite/nonnegative, one actor is held, and the central `_paper_inventory_parent` verifies IDs, pair/quote/market, child membership and owner inventory. It must not infer historical order pair or cost from a current position. Unknown/Live/mixed mode, two held positions, invalid quantity, incomplete scope and contradictory parent/child evidence remain unresolved in the public tests.

One pure-helper edge worth retaining as a negative final test: `position_plan_read_target` alone can return the held BTC bot when a malformed other-asset row reuses its bot ID. In my full FrontDoor public in-memory probe, the owner read executor marks that projection partial, no dependent parent reads occur, and `_minimal_read_answer` returns unavailable rather than a wrong plan. I found no delivered cross-asset leak, but the prelude helper should ideally reject duplicate positive bot IDs across the whole portfolio before any dependent read, so its local contract matches the later central certificate. This is bounded hardening, not a proven product bypass on valid producer data.

## Own validation and limits

Ran the new public `test_cfo_unique_held_inventory.py` and existing `test_cfo_context_parity_repair.py` on the dirty tree: **45 passed**. Reproduced the exact first-turn targetless stock certificate using the synthetic provider artifact, plus three negative reference variants. No source was changed. The 514 provider100 result remains terminal CLI1; these checks do not prove the successor fixes the full journey, other local matrix failures or authenticated live QA.
