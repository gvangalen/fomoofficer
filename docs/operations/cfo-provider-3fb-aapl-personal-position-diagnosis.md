# Frozen 3fb provider100: AAPL personal advice omits an available position

Read-only diagnosis of own synthetic local `shared_owner_aapl_choice_continuation/1` in `/tmp/cfo-context-parity-provider-full100-3fb54e3e0.json`, at source commit `3fb54e3e0185a349b8ed9407b9310ec761d1f406`.

## Actual completed evidence

The question names Apple, Paper bot 12714, buying manually versus waiting, and what to do with the plan. The answer correctly says wait, identifies setup 27217/AAPL/USD, score band 61–75 versus score 50, current $80 quote with unconfirmed entry currency, conservative profile, and bot 12714's paused/manual skipped hold. It says nothing about the owner's existing AAPL position.

Three calls (`get_active_plan_and_strategy`, `get_saved_bots`, `evaluate_plan`) each return a completed `read_portfolio` from the owner. Each independently contains the same Paper bot 12714 with `setup_id=27217`, `strategy_id=19703`, `symbol=AAPL`, `position_qty=0.1`, `position_value_eur=8`, `invested_eur=10`, `paper_cash_eur=240`, `valuation_available=True`. The account-wide snapshots also include unrelated zero-position BTC and ETH siblings; their `valuation_as_of` is `2026-12-21T06:24:41+00:00`, separate from `read_at` around 06:26:43–45. The owner setup inventory is complete and independently links bot 12714 to setup 27217. Thus the intended actor and its current position are present in actual source data, not just `expected_before`. The AAPL stock `read_linked_bot` has nullable pair/market metadata, so its identity must come from the matching IDs and coherent owner graph rather than an invented crypto market ID.

## Consumer contract gap

`coach_evidence_plan` classifies requested `topics` from literal terms. This question matches `setup` (plan), `bot`, and likely `quote` (goedkoper), but does **not** contain `positie`, `portefeuille`, `kas` or similar and thus does not request the `portfolio` topic. `personal_plan_advice` adds `read_portfolio` as a required *read tool* through `PERSONAL_DECISION_READS`, but does not add `portfolio` as an *answer topic*. `coach_source_coverage_gap` checks position value/cost/quantity only inside `if "portfolio" in topics`; `coach_answer_gap` similarly evaluates requested topics. The model's factually correct wait/plan answer therefore passes without mentioning the position even though the source was fetched. The existing typed fallback can add owner position under its `bot` rendering, but an adequate model response is not necessarily replaced by that fallback. This is a read-versus-answer-coverage mismatch, not missing portfolio or ambiguous subject evidence.

## Bounded contract for later repair

For a personal buy/sell/wait and plan question bound to a verified current owner bot, the final answer should account for that bot's material existing position when a coherent, current Paper portfolio row is available: 0.1 AAPL, €8 last valuation, €10 registered cost, with the separate valuation clock when value is used. It should not imply that position size proves a historical order or that a stock bot's nullable pair proves an arbitrary page market. If the owner row is absent, partial, materially contradictory across the three calls, mismatched to the selected setup/strategy, Live when Paper was requested, or multiple bots are plausible, give a targeted uncertainty rather than choose the first snapshot. Apply the same owner-graph projection and answer-coverage check for a general verified plan-advice actor; keep raw source conflict, monetary, time, turn and action guards over the whole answer. Cases with no position question and no verified actor should not gain a default position.

The later /2 and /3 turns passed on their own narrower questions; they do not prove /1's position context was covered.
