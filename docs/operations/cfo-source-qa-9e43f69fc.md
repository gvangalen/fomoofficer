# Independent incremental source QA: 9e43f69fc

## Verdict

**NOT_ACCEPTED_SOURCE: one retained P2, independently reproduced on this pin.** The conflicting prior bot-ID finding is closed. The normal filtered-prior-inventory rejection from the 07d report remains unchanged and is not waived by the coherence fix or green targeted suite.

Verified clean HEAD `9e43f69fcdddb735003eb19373236de244a1a5b1`, branch `codex/cfo-prior-snapshot-coherence-20261220`, `/Users/gvangalen/.codex/worktrees/cfo-prior-snapshot-coherence/fomoofficer`. Reviewed the complete product/tests delta from `07d6ab8b9dce862649038626cb3a856b1aff4090`, with the existing controller and parent/instrument contracts. This is local source QA only, not a provider, worker, production or release verdict.

## P2: The Normal Prior Position Read Still Lacks The Newly Required Global Inventory

References: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py`, prior `_paper_inventory_parent(prior_evidence, old.get('bots'), ...)` call, and `finn_v2_coach_source_fallback.py` `_paper_inventory_parent`'s all-inventories-unfiltered prerequisite. The latter remains unchanged by this delta. The existing position prelude legitimately reads a complete exact asset/quote inventory, not necessarily a global owner inventory.

Repeated independently against this exact 9e source, not merely carried forward by inspection:

- Immutable public `/tmp/cfo-score-band-quality-2b2ce67ef.json`, SHA256 `c36d74fee25adf3267ea722f083de2979e14dd77bd5033655653aedd59f185c9`, `position_value_not_cost` first+second actual tool projections.
- Prior question: `Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?`. Its completed prior trace proves setup12130 `Quality SOL USDT Rustig plan`, matching strategy8919/bot5930/SOL-USDT market230. Its inventory is complete true, asset_filter SOL, quote_currency_filter USDT, timeframe_filter null.
- Followup: `Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?`. Current actual projections contain the same held bot with current value8/cost10, a valid Paper account and complete unfiltered current inventory.
- Construct a consistent immediate completed owner7/conversation `portfolio-values` previous-subject wrapper from that setup, pass the actual old trace unchanged, and build the current contract with the REAL `build_turn_contract`. It selects the correct setup12130. These wrapper fields are explicit local test construction; the artifact does not expose the original persisted prepared metadata.
- Execute real `_minimal_read_answer` on 9e using these sources, same owner/conversation and previous-response flag.

Observed terminal **clarification_required / portfolio_value_cost_subject_unverified**:

> Welke Paper-positie bedoel je? Dan kan ik de huidige waarde, geregistreerde kostprijs en bijbehorende bot samen controleren.

Control changing only the prior inventory's three filter fields to null in an independent diagnostic copy: **completed / portfolio_value_cost_projected**, named bot, last-calculated8 and registered cost10, valuation `2026-12-20 02:56:09 CET` distinct from retrieval `02:58:20 CET`. No IDs, quantities, balances, quote, market, current data or contract change. The altered metadata is a diagnostic isolation, NOT valid normalization of a filtered source and not an implementation workaround.

Existing public `_position_value_cost_context()` also completes on 9e, while setting only its prior inventory asset_filter SOL/quote_filter EUR yields the same clarification. Thus the positive unit fixture's added prior GLOBAL inventory still masks the real producer's supported filtered shape.

Expected: exact prior instrument/held-bot proof must either accept the relevant properly scoped evidence the actual preceding route supplies, or the supported producer must supply the required evidence. Preserve current full-parent, owner/conversation/immediate, explicit pair/quote/market conflicts and snapshot-coherence boundaries. Do not relabel filters, choose a default or weaken source identity to make the test green. This is a local source/controller false rejection over actual old provider projections, not a fresh 9e runtime/provider failure claim.

## Prior Conflict Finding Closed

The new call passes the ORIGINAL prior snapshot's whole `bots` list, so same bot_id7 under another parent/quote can no longer be hidden by `[candidate]`. Independent full-controller repetition of the 07d conflicting prior snapshot (selected setup9/SOL-EUR plus duplicate bot7/setup10/strategy12/SOL-USDT, matching prior inventory entries and consistent aggregate totals) now gives **clarification_required / portfolio_value_cost_subject_unverified**, with no position amount in the answer. The current snapshot is otherwise unchanged and valid.

Additional independent controls:

- Unchanged coherent base: completed, `portfolio_value_cost_projected`.
- Repeated prior snapshot differing only in `read_at`, `read_at_utc`, `read_at_amsterdam`: completed; those are retrieval metadata, not changed source facts.
- Repeated prior snapshot with changed held quantity: clarification_required; material conflict is not hidden by set-deduplicating IDs.
- The targeted suite covers unavailable and Live prior snapshots, duplicate IDs across assets/parents and the existing real-contract/current duplicate/instrument/clock checks. These remain green.

No additional blocker was found in the incremental whole-snapshot coherence change itself. It does not repair the separate inventory-scope prerequisite above.

## Validation And Limits

Independently ran `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` on these existing files under `backend/fomoofficer-backend/backend/tests/`:

1. `test_cfo_coach_fact_boundaries.py`
2. `test_finn_guided_read_recovery.py`
3. `test_cfo_position_plan_parent.py`

**427 passed,104 warnings,10.09s,exit0**. This scoped selection is not a claim of independently reproducing Build's separate2606 total. The prior 07d independent eleven-module result2393pass remains attributed to 07d, not transferred to this pin. No test/assertion/case/threshold/skip was changed by QA.

Separate immutable c832 ALL78 content review is complete: **NOT_ACCEPTED_LOCAL77/78**, raw74/78 retained, with a genuine automatic-pass UTC/CET body/footer contradiction in `pair_choice_first_turn/2`. Report `/tmp/cfo-provider-all78-c83214ef7-qa.md`, SHA256 `74945a46709fc9ba75f241dd8fdc1e2bd29e2cb785e62cc183f9d0fd0b660533`. That report is not revised by this source review; current source behavior was not used to accept its answers.

No product/test writes, DB queries, provider calls, business fixtures, protected runner/authentication, production/browser activity, deployment or new agents. Worktree remained clean. Full backend/provider78/worker and persisted cursor/loader/transport attestation remain pending and outside this source review. No official live QA was started.
