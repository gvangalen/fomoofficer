# Architecture source review — 7e7d9d75e

## Scope

Read-only review of clean commit `7e7d9d75e5517ace1c41e7ec535d2680381f0a49` in the primary worktree against `70f5d2e7e`, including the existing score-band batch. Inspected the new position-parent proof, front-door preflight/selected-source path, score-condition/source-moment changes and focused tests. No source edits, provider, protected fixture, production or deployment calls. This is source assessment, not runtime acceptance.

## Sound structure

The repair reuses the existing preflight's real `read_active_asset`, complete saved-setup inventory and Paper portfolio before plan ambiguity. A pairless portfolio bot contributes only positive bot/setup/strategy parent IDs; exact symbol, quote, market and pair are independently proved by the current inventory and active instrument. The selected owner read then receives those IDs and retains the real preflight and selected results in the trace. This is the right boundary for the retained BTC/EUR case: the model's newest unrelated setup no longer gets to precede the position's saved parent. The helper also refuses incomplete reads, multiple bots, Live rows, conflicting pair hints, bad IDs and absent position quantity. No new action, storage or advisory service is introduced.

The score-readiness delta is within the existing shared condition/source verifiers. It masks typed dates/clocks before score threshold parsing and distinguishes a complete saved-band inspection/wait condition from a partial necessary lower bound. This is language-bound and still needs QA, but it does not change score source authority or execution policy.

## Blocker: an explicitly different or unknown plan can be overridden

`current_position_plan_request` in `finn_v2_bot_position_coach_answer.py:125–149` rejects `andere plan`, `alternatief plan`, `tweede plan`, etc. only when the qualifier is adjacent to the plan noun. An exact trading pair between them bypasses that rejection. `position_plan_inventory_target` then sees one positive pair and the sole position bot and returns its linked setup. With a valid two-setup BTC/EUR inventory and bot 31 linked to setup 77, pure read-only helper probes returned setup 77 for all of:

- `Wat betekent mijn BTC/EUR-positie voor mijn andere BTC/EUR-plan?`
- `Wat betekent mijn BTC/EUR-positie voor het alternatieve BTC/EUR-plan?`
- `Wat betekent mijn BTC/EUR-positie voor mijn tweede BTC/EUR-plan?`

These questions explicitly point away from the position bot's current plan. The new front-door branch sets `portfolio_plan_choice_id` from that helper before ambiguity, so it can turn this candidate into a selected-source answer. The inventory-name check also only recognizes names already in inventory. The same guard accepts literal unknown tails such as `... voor mijn plan Onbekend?` and `... voor setup X?`; they may default to the linked plan instead of asking which plan is meant.

**Required boundary:** implicit position-parent selection must prove the whole plan subject is the current linked plan, not merely one pair plus a position noun. Qualifier + optional instrument + plan/strategy/bot, unrecognized literal target tails, and explicit unknown or alternative subjects must defer to the ordinary resolver/clarification. Preserve true generic `mijn plan` and the retained target question. Add helper and actual front-door regressions for these forms; tests that only cover adjacent `mijn andere plan` do not establish this boundary.

## Verdict

**NOT CLEARED — one source-selection blocker.** The reported 1,210 CFO tests are Build evidence, not my measurement. Full integrated gates and independent live QA remain necessary after the subject guard is fixed.
