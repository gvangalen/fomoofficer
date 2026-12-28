# Architecture review — `584c751383c822233e4f82b99de6705dbc55ec70`

Read-only review of `1625cb4cb..584c75138` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. I inspected the three changed application modules and the new targeted tests. I did not edit product source, run provider tests, or access production/protected fixtures. The 612 focused tests and four replays are Build evidence, not independent measurements here.

## Scoped finding: temporal action identity is not bound to the readback

`render_strategy_configuration_source_readback` accepts a question asking what was “zojuist veranderd”, then renders whichever current setup/strategy pair was read (`finn_v2_guided_read_scope.py:983+`). It validates the strategy's parent and instrument against the current setup target, but does not bind that strategy's global ID to the confirmed recent `update_strategy` action. `_minimal_read_answer` passes no action result into this renderer (`finn_v2_run_service.py:2713+`). The new positive test deliberately supplies an action result for strategy `999` and still accepts a readback for strategy `92` (`test_cfo_coach_fact_boundaries.py:654+`).

The renderer avoids claiming a before/after diff, which is good, but in this temporal question it can still present an unrelated current strategy as the answer to “what did you just change?”. The owner-scoped resolver generally refuses multiple unnamed strategies under one setup (`finn_v2_entity_resolution_service.py:1183+`), yet that does not prove that the *just changed* strategy is the one read, especially when the current workspace setup differs from the updated strategy's parent.

Minimal correction: for `asks_change`, require an immediate, same-owner/same-conversation succeeded `update_strategy` result, match its positive global strategy ID to the completed current strategy read, and match the current setup parent. If that lineage is absent, allow a purely current-state question through the ordinary read path but do not use this temporal readback. The previous-value comparison remains out of scope unless its pre-update value is separately verified. A regression should cover action on a different strategy with a coherent current setup read, and a missing immediate action.

## Other boundaries

- The new typed renderer discards the model's rejected currency prose, uses completed current `read_active_setup`/`read_linked_strategy` rows, checks one setup target, positive integer IDs, parent and instrument equality, and labels unconfirmed price levels as unitless. It keeps `base_amount` currency separate from price-level currency. These are sound current-state boundaries.
- The style fallback reads current profile/inventory after a stale-score assertion and reruns the source, entity, price and turn-contract checks. It does not promote the prior score into a current observation.
- The shared source alias now covers singular/plural score measurement wording. The preparatory infinitive exception is attached to a specific current-score phrase and refuses a later finite assertion in the same sentence. A false rejection is possible for a separate, unrelated finite clause, but I see no scoped authority escalation from this delta.

Release status: this is source review only. Full backend, provider, action and independent live QA gates remain necessary on the exact frozen source.
