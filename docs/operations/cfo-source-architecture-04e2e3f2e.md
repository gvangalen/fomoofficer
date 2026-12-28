# Architecture review — 04e2e3f2e3568fc6f4a0225e754f40ed4493248e

## Scope

Read-only review of the clean pinned source against `7064019dcc685b94d113a62155556b95b78241c9`: current plan source resolution, answer and durable subject flow, fixed execution amount guard, quoted source clock repair, and `test_cfo_plan_source_resolution.py`. I inspected the real front-door reference path and ran only a pure local resolver repro using the new test fixture; no shared runtime, database, provider, protected fixture or product edit. This is source judgment, not release acceptance.

## Blocker: an exact pair is not a unique plan

`resolve_current_plan_sources` in `finn_v2_guided_read_scope.py` (~1268, `kind == 'first_check'`) declares a unique parent when completed `read_active_setup` rows for the positive pair agree. It does **not** check the completed owner inventory for other setups on that same pair, nor require an independently verified prior selected setup. A model-selected/current-page setup read can therefore decide which of two saved BTC/EUR plans the user meant by “mijn BTC/EUR-plan”. The route runs before the existing general recovery, renders advice, and `verified_plan_source_subject` can persist this choice.

Concrete pure repro on this exact source: start from `test_cfo_plan_source_resolution.sources('BTC','EUR',2)`, add a second BTC/EUR setup with `sibling(rows,'EUR',2)`, leave both IDs **9 and 10** in the complete unfiltered inventory, and remove only the second setup/strategy/bot direct read. For `Ik bedoel mijn BTC/EUR-plan. Wat is nu de eerste controle?`, with `contract.targets=[]`, the resolver returns `unique_current_parent` for ID **9**, renders a plan answer, and mints a `paper_bot` focus for ID **9**. The user supplied a pair, not setup 9. Reversing which same-pair setup was directly read would change the selected plan.

For `first_check` require one complete, coherent owner inventory projection proving **exactly one** matching setup for the positive pair (including quote/market/timeframe semantics), or a separately owner-verified explicit name/ID/selected-parent continuation tied to this user request. A model turn target or one direct setup read alone is insufficient. If two same-pair plans remain, ask which setup and do not mint a focus. Add a controller and durable-subject regression with two same-pair inventory rows but only one direct read, plus the single-EUR-plan positive case. This is a source-authority blocker for the new route.

## Other reviewed boundaries

- The held-position branch derives its parent from an account-wide coherent Paper snapshot and a complete owner inventory, then checks current strategy/bot identities. It does not use a sibling's last-read position as authority. `record_verified_setup_subject` now calls the same resolver for recognized requests, and `verified_selected_setup` recomputes a held-position focus from the source graph and visible typed answer. This addresses the prior EUR-position/last-USDT-read failure for that bounded request.
- The front door's `subject_reference` obtains the prior `verified_selected_setup`, then supplies its ID as a resolver target for a **fresh owner read**; the current answer still checks new source facts. The new held-position certificate is not copied as current score/decision evidence. The first-check ambiguity above is the point where an unproved certificate could be minted and then legitimately reused by this path.
- `conflicting_relevant_sources` retains the proved controlling parent and names contradictory same-filter inventory projections, without asserting an alternative band's current value. The renderer filters to original rows for the selected pair and reruns the existing score, time, entity, price and turn-contract checks. It is not a storage or action path.
- `fixed_execution_amount_scope_gap` blocks the specific inference from a fixed **per-execution** amount to a cumulative extra-buy ban; it leaves distinct score/entry rules and genuine per-execution comparisons alone. This is a bounded prose guard, not a budget calculation.
- `_source_repair_protected_spans` prevents a score-clock repair from editing quoted or attributed source text, including stored profile goals and reasons. It only constrains the existing one-field repair and leaves full post-verification in place.

## Structural limitation

The source outcome is shared between immediate answer and durable focus, which is the right boundary. Its entry classifier `plan_source_request_kind` still uses narrow whole-sentence patterns for the four QA question shapes. Other phrasings remain on the existing coach routes. That is a deliberate coverage limit, not a demonstrated failure of the pinned four-case route; it should not be presented as a general solution for all personal plan questions. Avoid adding more per-sentence patterns as the primary way to expand coaching coverage.

## Outcome

**NOT CLEARED** for the new first-check route until same-pair plan identity is proved independently of a model-selected direct read. The other inspected changes have no additional scoped architectural blocker. Full backend/provider validation and independent QA remain separate.
