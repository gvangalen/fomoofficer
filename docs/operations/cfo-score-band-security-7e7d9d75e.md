# Security source review — 7e7d9d75e5517ace1c41e7ec535d2680381f0a49

Read-only review of the clean frozen worktree `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`, compared with `70f5d2e7efb58b4a5b2f3307dfc5b6fb809d25c2`. Scope: current-position parent selection and readiness/score-condition source guards. No protected fixtures, provider calls, production or release tests.

## Result: NOT CLEARED

The two original examples are fixed: “een onbekend plan” and “op 7 december” return no current-parent target. However, the shared `current_position_plan_request` in `finn_v2_bot_position_coach_answer.py` still accepts the following explicit scopes, and `position_plan_inventory_target` returns the current position's setup 77 using `parent_reads()`:

- **P2 historical scope:** “Wat betekent mijn BTC/EUR-positie in 2025 voor mijn plan?”, “... in december ...” and “... vorig jaar ...”. Month-only, year-only and `vorig jaar` are outside the current date/history rejection pattern. Current owner lineage is insufficient to identify the plan for those historical periods.
- **P2 unknown target:** “Wat betekent mijn BTC/EUR-positie voor een niet bestaand plan?” is accepted as if it referred to the held position's current parent. The phrase explicitly denies that the target exists. It should not be silently mapped to setup 77.

The helper is invoked by `finn_v2_responses_front_door.py` only for read-only personal plan advice, with no pending operation and an explicit catalog pair. It requires completed owner-bound Paper portfolio, complete exact-pair inventory, a matching asset read, one positive-position Paper bot, positive integer IDs, a unique setup row and linked bot/strategy IDs. The second read targets that setup and uses the existing typed renderer/turn contract. No auth, executor, action schema or permission change was present. The readiness delta expands bounded future-check wording and keeps the separate score/source verification; I found no action authorization change in the reviewed diff.

I personally ran only pure helper probes against the public local test fixture and inspected source/tests. I did not run the 1,210 tests reported by Build, full backend, provider, worker, CI or independent QA. Source review is not runtime acceptance.
