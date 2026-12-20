# Security diagnosis: persisted setup subject after a multi-plan coach turn

Read-only diagnosis of public source in `/Users/gvangalen/.codex/worktrees/cfo-scoped-prior-position-proof/fomoofficer` and sanitized local artifacts `/tmp/cfo-provider-all78-9e43f69fc-qa.md` and `/tmp/cfo-9e-context-continuity-source-projections.json`. No code edits, protected QA, secrets or production access. This is a design boundary, not a release verdict.

## Confirmed failure

The `pair_first` request asks what to do with **the user's small Bitcoin position**, without selecting a quote. Its accepted answer identifies the current held Paper position as BTC/EUR via bot 6190 and setup 12621, then mentions BTC/USDT setup 12622 as a separate alternative. The owner-bound trace contains a complete account portfolio with one positive BTC position at bot 6190/setup 12621, a complete inventory with both saved BTC setups, completed exact EUR setup/strategy/bot/score reads, then a completed sibling USDT setup/strategy read. `turn_contract.targets=[]`; a later generic `evaluate_plan` bundle has unavailable setup scopes.

The persisted `verified_setup_subject` is **USDT setup 12622**, not the held EUR setup 12621. In `finn_v2_run_service.py` around 3768-3813, the terminal path constructs `current_view` and calls `verified_selected_setup(current_view)`. With no single contract target, `finn_v2_verified_setup_reference.py` around 166-204 scans completed tool calls in reverse order. Because the answer mentions the USDT alternative's name, the last completed `read_active_setup` becomes the subject. It treats read order plus visible mention as topic authority. The wrong subject is persisted owner-bound, so owner verification alone does not correct this within-owner sibling-pair error. The later unavailable generic bundle neither proves USDT focus nor invalidates the completed exact EUR read.

## Safe focus certificate

Add a narrow server-owned focus proof for **current held position** questions before the reverse-trace fallback. Derive identity from current-turn trusted owner reads, never from model wording or tool order:

1. Require a completed, same-owner/same-conversation, read-only terminal with no pending proposal/action. The request must actually target the user's current position. Extract its single catalog asset from the request; reject multiple assets, foreign/unknown objects, historical positions, or an explicit competing plan reference.
2. Require coherent completed **account-wide Paper** portfolio snapshots (`asset is None`, Paper environment, no broker holdings), globally unique positive integer bot IDs, and exactly one relevant positive finite-quantity held bot for the requested asset. If several held bots or a conflicting snapshot exist, persist no single subject.
3. Join that bot's positive integer `bot_id/setup_id/strategy_id` to a complete, count-consistent owner inventory that covers all quote variants for the asset. Require exactly one parent row and linked Paper bot/strategy, with catalog asset, pair, quote and market matching every supplied bot field. Reject conflicting inventory snapshots and parent metadata. A model-selected pair or workspace default is not evidence.
4. Require the exact held parent to have a completed `read_active_setup` and matching `read_linked_strategy`/`read_linked_bot` (when available in this read path). Same-ID contradictory reads refuse. Completed sibling USDT reads are allowed, but never override the held EUR focus. Generic later unavailable scopes are not affirmative selection.
5. Persist the proved parent plus an origin such as `held_position`, exact instrument identity and bot ID. The final delivered answer should identify that same parent as the held position before saving a conversational focus; this is only a visibility/alignment gate. The source rows, not answer prose, choose the ID. If the answer contradicts the proof, withhold subject and let ordinary answer validation/recovery handle the answer.

For an **explicit positive user pair**, the user's exact pair takes priority over an implicit held-position focus, including a direct `BTC/EUR, niet BTC/USDT` correction. Require one positive supported catalog pair after direct exclusions, one matching owned setup/instrument in completed owner reads, and no contradictory positive pair or unresolved named/ID selector. A separately held BTC/EUR position must not silently rebind a user's explicit BTC/USDT question. If the explicit pair maps to multiple owned setups, persist no subject until the user chooses one. A pair alone is not a historical order pair or trade permission.

Avoid converting a generic answer that mentions several plans into one selected subject via `answer includes name` or reverse `tool_trace`. The certificate should be produced by the same source proof used for the delivered typed answer (or checked against the delivered answer as a consistency gate), and stored with its provenance. On the next turn, use `held_position` only for matching position/own-plan pointers; an explicit other pair/name/bot overrides it, and current owner reads must revalidate the parent before advice. Do not copy the subject into action/proposal authorization.

## Verification cases

- Public trace shape: held BTC/EUR parent12621; completed later sibling USDT12622 and unavailable generic bundle; persisted focus must be EUR or absent, never USDT.
- Reverse read order of EUR/USDT calls and vary answer paragraph order: focus stays bound to held EUR.
- Explicit EUR correction with excluded USDT selects EUR; explicit USDT request uses owned USDT setup only if unique, without borrowing EUR position.
- Two positive BTC bots, duplicate bot ID, missing/filtered quote inventory, changed setup/strategy/market, foreign owner/conversation, stale/failed predecessor: no single focus.
- Accepted answer discusses another setup but never labels it as the held parent: no last-mentioned-plan takeover; next-turn source reads remain mandatory.

The separate local content failures about generic plan choice and alternative-plan explanation remain QA/Architecture questions. This report addresses only the persisted subject's security provenance and continuity.
