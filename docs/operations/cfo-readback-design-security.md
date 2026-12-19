# Security design check — CFO source clocks and strategy readback

Read-only design review on frozen 1625cb4cb. I inspected the current score-time guard, strategy read schema, saved action-result shape, and existing verifier use of `recent_action_result`. No product edits or runtime/protected tests.

## Source-clock and preparatory wording

`scoremeting` is already a score noun, but a component-source time clause using `scoremeting` or `onderliggende scoremetingen` needs the same source alias and component-clock check as `indicatorbronnen`. Keep numeric score attribution and pair selection unchanged. Tests should include a wrong UTC component statement beside a correct oldest-source CET footer, in both sentence orders, and a currentness statement for the new aliases.

A preparatory infinitive exemption should attach to the same currentness phrase, e.g. `de actuele SOL/EUR-score te controleren`, and only when it describes a future check rather than a completed observation. Do not waive `de actuele score is gemeten; ... te controleren`, a second assertion in the same sentence, or a separately asserted current source. Run the existing full source-time guard after any recovery.

## Strategy update readback

A useful typed readback can state the current persisted `base_amount` with EUR only when the fresh `read_linked_strategy` row itself attests that amount and currency, and the completed `read_active_setup` plus linked strategy agree on exact positive integer setup/strategy IDs, owner-bound selected contract target, instrument symbol, pair/quote/market, and parent relation. Multiple or conflicting completed rows should fail closed. For entry/stop/target levels, keep the adapter's `price_currency_status=unconfirmed` boundary: show bare saved levels or explicitly unknown unit, never append EUR from the strategy contribution currency.

The current state alone does not establish a transition. Say `nu €120` from the fresh row; say `was €X` or `ongewijzigd` only if a verified, same-owner and same-conversation `update_strategy` result matches the exact global strategy ID, succeeded execution and canonical prior field, and the fresh readback corroborates the new value. The action result stores an entity ID as a string, so parse it strictly as a positive integer; reject bools, malformed IDs, wrong entity/operation, stale or conflicting result, or missing prior field. A result without verified prior value cannot support an old-value or unchanged claim.

The typed response should use only current-turn owner reads and validated action evidence, contain no model-text unit stripping, issue no new action, and pass the existing price, entity, source-time, factual and turn-contract checks. Tests should include a successful update with readback, unavailable/mismatched readback, wrong owner/conversation/entity, multiple strategies, unknown level units, and a stale action result. No live order or bot behavior is implicated by this read-only path.
