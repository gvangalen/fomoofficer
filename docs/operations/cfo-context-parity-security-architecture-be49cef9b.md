# Read-only Security and structural review: be49cef9b252264adbc6825cdb0aea246075077f

Verdict: **NOT CLEARED** for the requested exact-pair zero/unknown-position repair. This is a source review, not a local provider, CI, deployment, or live QA verdict.

Scope: clean HEAD in `/Users/gvangalen/.codex/worktrees/cfo-explicit-pair-read-target/fomoofficer`, delta from 5c17. I read the changed helper and tests and traced every production call site through FrontDoor, ReadExecutor and the factual-answer verifier. I ran three public relevant test modules in the compatible local venv: 53 passed. The author reports 523 tests; I did not repeat that suite. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## Blocker 1: new exact-pair branch does not reach the explicit-pair read flow

`position_plan_read_target` now accepts an explicit pair with missing/zero quantity, but `finn_v2_responses_read_executor.py` at the position prelude selects that helper **only when `implicit_position_quote`**. For an explicit quote, it calls `position_plan_inventory_target`, which still calls `_unique_held_paper_bot` and requires strictly positive finite `position_qty`. `finn_v2_responses_front_door.py` also calls the new helper in the specialized bot-position route, but `bot_position_coaching_asset` returns `None` for any slash pair. The verifier mirrors that specialized route. Thus the new test directly exercises a helper branch that the relevant public explicit-pair route does not use; an explicit BTC/USDT question with absent or zero quantity still cannot obtain the proven parent via this change. Preserve the existing complete owner inventory, instrument and graph certificate before dependent reads when correcting the routing.

## Blocker 2: contradictory instrument fields can select a parent target

Public in-memory repro of `position_plan_read_target` with one completed owner Paper portfolio row: `bot_id=7`, `setup_id=9`, `strategy_id=8`, `symbol='BTC/USDT'`, `pair='BTC/EUR'`, `trading_pair='BTC/EUR'`, `quote_currency='EUR'`, `position_qty=None`, and user question `Wat betekent mijn BTC/EUR positie voor mijn plan?` returns `{asset:'BTC', setup_id:9, bot_id:7, quote_currency:'EUR', environment:'paper'}`. `_unique_explicit_pair_paper_bot` compares only the base of `symbol` and never rejects a conflicting slash quote, nor validates a supplied market identifier against a fresh instrument. This is a wrong-pair read-target authority risk if the branch is wired to production. Require all supplied instrument identity fields to cohere, then rely on the fresh owner inventory/parent/market check before asserting plan facts. This does not imply a cross-owner leak: the portfolio and later reads remain owner-bound.

## Boundaries still present

The new helper requires a Paper row, positive exact integer bot/setup/strategy IDs, unique portfolio bot IDs, a unique exact pair candidate, and finite nonnegative supplied quantity. It does not itself claim a held position or valuation. The prior implicit holding selector and the same-event decision conflict checks were not changed. These facts do not close the two blockers above.
