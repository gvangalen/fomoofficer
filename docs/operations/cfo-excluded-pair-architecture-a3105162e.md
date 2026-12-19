# Architecture review — a3105162ebeccbff8e891443caecad2226a802d3

Read-only review of the incremental application delta from `ee70c30ab5d411e4a101a715964638f69d8ede27` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. No provider, production, or protected fixture checks.

## Blocker: parenthesized unit repair lacks selected-parent binding

`_repair_parenthesized_unconfirmed_units` selects the sole completed `read_linked_strategy` row and matches only the numeric level before removing `€`, `USD`, etc. It does not check that this strategy's `setup_id`, symbol, pair, quote or market matches the selected `read_active_setup`/turn-contract target. Thus a turn about a selected BTC plan with entry `100` could have an unrelated SOL strategy read with entry `100`: the helper would turn `BTC instap (€100)` into `BTC instap (100)`. The later `_price_relation_claim_supported` then sees no unit. `_saved_entity_type_supported` treats any completed linked strategy as sufficient presence, and `turn_contract_gap` does not validate entry-value parentage. Require exact selected-parent/instrument proof, or refuse this repair on mixed/missing parent evidence. Add a wrong-parent same-number regression.

## Other reviewed boundaries

The time-only oldest-source repair is narrowly gated by one attested pair/market/score/source-clock candidate, an exact source-field shape, a completed matching `read_active_asset`, no historical question, and subsequent full source validation. It does not substitute report/read time. The extended price-unit detector correctly catches parenthesized and approximate unit claims while allowing separate cash, quote, and contribution amounts. The current unit tests cover changed values, unconfirmed status, duplicate rows and rejected timestamps; they do not cover the wrong-parent same-number case above. The parent's focused run reports 265 passing tests. Earlier failed QA evidence stays in force until the blocker is closed and fresh full gates/live QA pass.
