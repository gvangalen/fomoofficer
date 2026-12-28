# Architecture source review — 378418f71

## Scope

Read-only review of clean commit `378418f716445664cfbea925d2572d03d730bf80` in the primary worktree against `7e7d9d75e`, including the retained NOT CLEARED finding for that source. Inspected the new whole-request position-parent gate, unchanged inventory/portfolio parent proof, front-door preflight and added regressions. No source edits, provider, protected fixture, production or deployment calls. This is source assessment, not runtime acceptance.

## Finding

The earlier wrong-parent blocker is closed. `current_position_plan_request` now accepts only a complete affirmative current position→own plan question with a bounded read instruction. An inserted instrument between `andere/alternatieve/tweede` and `plan`, an unknown literal plan/setup tail, a historical qualifier, or an extra action instruction cannot be consumed as part of that grammar. Pure read-only probes returned true for the retained `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.` and false for the reported `andere BTC/EUR-plan`, `plan Onbekend`, and `setup X` variants. The new front-door tests also assert these forms do not take the selected-source branch.

The unchanged parent proof still requires the current complete Paper portfolio, one positive position bot with typed IDs, a complete pair-filtered saved inventory, exact active instrument/pair/market and matching linked bot/strategy IDs. The current bot's pairless portfolio row remains only an ID candidate; the inventory proves the pair. Explicitly named or other plans defer to the ordinary resolver. No new read service, action authority, storage contract or fabricated evidence was added.

The affirmative grammar is intentionally narrow. Other natural wording may use the ordinary model/read path, but it no longer silently selects the position's plan. This is a quality/coverage boundary for the public matrix, not a parent-authority bypass. A question naming different position and plan pairs can match the general grammar, but the unchanged helper rejects its two positive pair mentions before any selected parent is returned.

## Verdict

**No remaining scoped Architecture blocker found in this delta.** The reported 63 parent tests and broader 1,210 CFO tests are Build evidence, not my measurement. Fresh full backend/provider/action gates and independent authenticated live QA remain necessary; this review is not release acceptance.
