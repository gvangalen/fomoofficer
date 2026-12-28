# Security source review — 04e2e3f2e3568fc6f4a0225e754f40ed4493248e

**Verdict: NOT CLEARED (three source-authority blockers).** Read-only review of the clean `7064019dcc685b94d113a62155556b95b78241c9..04e2e3f2e3568fc6f4a0225e754f40ed4493248e` delta in `/Users/gvangalen/.codex/worktrees/cfo-source-resolution-outcome/fomoofficer`, plus the subject persistence/turn-contract seams. `git diff --check` was clean. I ran the new public `test_cfo_plan_source_resolution.py`: **49 passed**. Build's full backend run is separate; source review cannot accept provider, protected QA, deployment or live behavior.

## 1. Explicit pair is treated as a unique owned setup

`finn_v2_guided_read_scope.py`, `resolve_current_plan_sources`, branch `kind=='first_check'`, selects the one *completed active setup read* for a user pair, but does not establish that the owner's complete inventory contains only one setup for that pair. `_unique_plan_inventory_child` proves the selected plan's child, not that the pair is a unique plan selector. `_selected_setup_sources_match` likewise checks that selected setup appears in inventory, not that it is the only same-pair setup.

Public-fixture reproduction: `sources('BTC','EUR',2)` plus `sibling(...,'EUR',2)` creates two owned BTC/EUR setups. Retain the complete two-row inventory but only completed active setup/strategy/bot rows for SID9. Ask `Ik bedoel mijn BTC/EUR-plan. Wat is nu de eerste controle?` with no name or ID. Resolver returns `unique_current_parent` SID9, renders 61–75 advice, and `verified_plan_source_subject` mints an `exact_user_pair` `paper_bot` focus BID7. The model/tool choice silently becomes owner-plan authority. Require a coherent complete owner inventory covering the exact pair and exactly one matching setup, or a separately verified explicit name/ID/held bot; otherwise return unresolved/directed clarification. Do not treat pair-only wording as unique when two owned plans share it.

## 2. A proved prior pair conflict is erased by current-child fallback

For `rule_origin` and related prior-context paths, the prior certificate may be an older owner-bound schema containing setup ID/name/asset but no pair. The resolver computes `prior_child = _unique_plan_inventory_child(prior_rows,parent)`. When the previous completed inventory proves a different quote/market, this returns `None`; `expected_child = prior_child or inventory_child` then uses the *current* child and succeeds. The existing optional prior pair check only runs when the field is present on the certificate.

Public-fixture reproduction: previous completed trace for SID9/name `Eigen plan` is SOL/USDT market3, with owner7/conversation `plan-sources` and legacy `verified_setup_subject` lacking pair. Current completed sources rebind the same SID/name/BID/strategy to SOL/EUR market1. Ask `Waarom gebruikt deze bot juist die scoreband? Lees alleen.` Resolver returns `unique_current_parent`, `verified_previous_parent`, SOL/EUR and renders its current band. A present previous completed instrument conflict must reject/clarify even when the certificate is old; no current inventory fallback should turn a failed prior proof into an affirmative same-plan continuation. Revalidate exact previous pair/quote/market from prior completed reads, while allowing genuinely missing old metadata only through a clearly bounded re-identification path.

## 3. Linked strategy parent metadata is ignored when minting a bot certificate

`_unique_plan_inventory_child` validates linked strategy ID uniqueness but does not validate any supplied `setup_id`, symbol, pair, quote or market on that linked strategy row. It can certify `bot_bound=True` despite a contradictory child-parent graph. The existing `_paper_inventory_parent` has stricter optional child metadata checks that this new helper can reuse.

Public-fixture reproduction: in a complete current SOL/EUR inventory for SID9, change only `linked_strategies[0].setup_id` to 999 (keeping strategy ID11). With completed matching active setup/strategy/bot reads, `Waarom gebruikt deze bot juist die scoreband? Lees alleen.` still returns `unique_current_parent`, `bot_bound=True`; `verified_plan_source_subject` mints a `paper_bot` certificate for BID7/strategy11. Reject a conflicting linked strategy parent/instrument before certifying a bot focus. Test other optional parent/instrument fields and bool/int identity collisions.

## Other reviewed boundaries

- The new held-position path does require coherent account-wide Paper portfolio reads, a positive unique held bot, all-quote owner inventory, catalog pair/market identity, and matching active parent/child reads. It correctly avoids taking the later sibling plan merely because that tool completed last. The `verified_selected_setup` held branch recomputes from source proof rather than trusting its saved subject.
- The minimal read projection is behind read/evaluate intent, no execution intent and no proposal, with source-time, entity, price, cost and turn-contract checks. I found no direct action or cross-owner expansion in the reviewed call site.
- The source-clock repair now protects quoted and stored profile/name/description/reason literals and still reruns `current_source_moments_supported`; I found no separate clock-laundering blocker in this delta. The fixed execution amount guard is a bounded claim detector, not action authority.

No product edits, shared runtime/DB actions, provider calls, protected fixtures, secrets or production access were performed.
