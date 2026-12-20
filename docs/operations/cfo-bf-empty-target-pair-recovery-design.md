# Read-only Architecture design — explicit-pair coach recovery with empty targets

The two local synthetic bf provider exchanges (`/tmp/cfo-explicit_other_quote_btc_usdt-bf.json`, `/tmp/cfo-explicit_other_quote_sol_usdt-bf.json`) ask a read-only personal question about one explicit positive USDT pair. They contain completed exact USDT setup, strategy, score 41.7, bot and complete pair-filtered inventory; later calls also read the separate EUR position/score. The turn contract has `targets=[]`, so the existing ordinary typed recovery refuses the answer even though the exact user pair is source-bound. The raw prose is rejected by the score-condition guard; no bad answer should be released to avoid a generic question.

## Bounded source proof

Allow `ordinary_coach_recovery_subject` to derive an **ephemeral local candidate** when the contract target list is empty, only when all of these are true:

- The user wrote exactly one positive catalog pair, with no competing positive pair, unknown quote, negated target, Live/history/action request, or unconsumed second subject. The existing complete affirmative ordinary-question grammar must still consume the entire request.
- Completed current-turn `read_active_setup` rows for that exact pair/market collapse to one unique positive integer setup ID and one stable stored name/condition version. Repeated equivalent reads are acceptable; two IDs or conflicting same-ID versions are not. A page default or model-selected quote does not count as user intent.
- A completed `read_active_asset` confirms that pair and market; linked strategy and linked bot IDs are checked against the selected setup and market. All complete relevant inventory snapshots agree on the same row and linked children through the already shared inventory-coherence helper. The account-level Paper reads remain account-wide and coherent; a sibling EUR position is not relabeled USDT.
- The current exact-pair score's value, source moment and availability pass the existing score proof. Keep historical order-pair proof separate from current valuation pair. Use `exact_pair_read_evidence` for the recovered renderer and coverage, then run all current fact, score-condition, time, entity, profile, price, cost and turn guards. Do not copy the candidate into database state or claim the existing contract already selected it.

The artifact's `read_active_setup` appears more than once for the same USDT setup, especially SOL; count distinct coherent IDs/versions, not raw row count. The later EUR reads should neither substitute score 50 nor invalidate the explicit USDT read merely by being present.

**Continuity check:** `turn_contract.targets=[]` remains a potential follow-up limitation. `verified_selected_setup` can fall back to a visible stored name and tool trace, but a response that also names an EUR plan as contrast may be ambiguous. Test an immediate same-owner same-conversation follow-up and a foreign/stale one. If it cannot retain the USDT subject, a future source-derived verified-subject projection can be considered; do not manufacture a target from the model's words.

## Unsupported user-price attribution

The AAPL question says Apple is cheaper today but supplies no numeric price. The model's `$80 ... dat is lager dan je zegt` attributes a numeric comparison to the user. `_price_relation_claim_supported` currently checks saved entry/quote relations, not whether the user supplied the compared price. Add a narrow user-message provenance check near the existing final price guard: when model prose explicitly claims a quoted current price is above/below a price the user *said, named or gave*, require an actual numeric user-written reference for that instrument and matching quote/currency. A general qualitative “goedkoper” does not prove a specific comparison amount. On failure, discard that model clause and use the existing typed source recovery; do not guess a user price. Do not reject ordinary statements that merely repeat the user's qualitative direction without inventing a numeric reference.

Meaningful negatives: two same-pair setup IDs, changed setup/strategy parent between reads, a pair-filtered singleton conflicting with an asset-wide inventory, USDT requested while only EUR score is available, a negated USDT request, no explicit pair, foreign owner, no verified score clock, Live portfolio, and an answer with a numerical “je zegt” comparison but no user numerical price. Positives: BTC/USDT and SOL/USDT exact pair with separate EUR holdings, repeated coherent USDT reads, and a user who actually wrote a comparable numeric price.

No new advice layer, score policy, storage, execution capability or asset-specific answer text is needed.
