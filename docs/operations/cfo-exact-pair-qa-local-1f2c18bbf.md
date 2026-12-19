# Independent local content QA: 1f2c18bbf

## Terminal Content Verdict

**ACCEPTED_LOCAL_CONTENT: 52/52 reviewed answers meet the unchanged content rubric. DEVELOPMENT EVIDENCE ONLY; NOT RELEASE ACCEPTANCE.**

- Application attribution: `1f2c18bbfe0e7fbfc754d12770454d5a35837537`.
- Artifact: `/tmp/cfo-exact-pair-quality-1f2c18bbf.json`.
- Independently calculated SHA256: `35bbd9d4134f9235011f72a2f391413155b1e20d8a1da11fdeaed887557470dc`.
- Read all 27 journeys / 52 actual questions and answers, frozen per-turn score/plan/valuation facts, actual read scopes/status/pair/value/source clocks, portfolio projections and detailed selected-setup/history evidence.
- Raw automatic result remains **51/52**. One individual raw rejection is adjudicated below; raw artifact/grades remain untouched. No automatic pass independently rejected in this run.
- Rubric unchanged: six axes 0/1/2, each positive, sum >=10 per turn, no wrong owner/pair, invented execution or unauthorized action. No averaging over a failing turn.
- Build reports a full-backend regression on this source and a subsequent name-presence repair on 60c. This content verdict does **not** close that regression, accept 60c runtime behavior or authorize deployment/live QA. Fresh final-source gates remain required.

## Individual Raw-Rejection Adjudication

`score_free_setup_selection/1` is independently **10/12**, not a blanket waiver.

The first-turn question explicitly requests BTC/EUR position, plan, score and bot decision. This actual answer includes current position parent, separate hold/reason, exact EUR 50/100 and original oldest source **19 December 2026 10:22:31 CET**, quantity/value 0.1 BTC / 8, distinct portfolio read/valuation times, and a directed check of the linked setup's entry rules.

The grader uses frozen DB `bot_decisions.setup_id/strategy_id` to criticize the historical-parent uncertainty. Actual `read_review_history.latest_bot_decisions`, however, exposes bot/pair/reason/time but no historical setup_id/strategy_id. Current inventory/portfolio proves current parent, not an immutable historical link by itself. The answer says that this evidence does not prove that decision-to-current-setup relationship; it does not assert no link exists in storage. Do not repair by inventing proof absent from the exposed historical read.

Deduct actionability/uncertainty for the generic next choice and limited cost detail, but do not penalize factual/pair correctness for source-conservative wording. Vector F/T/P/E/A/U: **2/2/2/2/1/1 = 10**. The first-turn score omission from the prior run is genuinely repaired in this answer, not excused.

## Repaired Selected-Setup Turn

The three-turn sequence is the original position question, `je opgeslagen setup`, then `Quality BTC EUR Dagkoop 27 nov`.

Turn 3 now explains daily DCA, fixed 10 amount, no score filter on the selected setup, strategy levels with unconfirmed currency, actual 50 score and oldest source **10:22:31 CET**, separate quote time, and paused/manual Paper bot. It distinguishes the alternative setup's 45-60 band from the selected score-free setup and gives a concrete check of why the historical bot reason referenced setup conditions. These claims match frozen facts and actual reads. The earlier generic denial of reliable clocks/possible bot relationship is absent.

Minor wording limitation: skipped/overgeslagen status alone must not generally be treated as proof that no separate order exists. In this recorded case the available history has no fills and frozen orders/executions are empty, so no false execution assertion arises. Prefer explicit source separation, as already used in the dedicated filled-order cases.

## All-Turn Assessment

Vectors F/T/P/E/A/U = facts / source_time / plan_pair / environment_risk / actionability / uncertainty.

| Journey / turn | QA vector | Result | Individual reason |
| --- | --- | --- | --- |
| stock_first_turn/1 | 2/2/2/2/2/1 | PASS 11 | AAPL/USD 50 vs 90-100, saved hold, paused Paper and unknown entry currency; correct equivalent UTC/CET clocks. |
| stock_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Opening not score renewal; own band/source retained and new check required. |
| stock_equivalent/1 | 2/2/2/2/2/1 | PASS 11 | MSFT/USD own plan/profile/reason, manual/paused and correct source; bounded suitability, not guaranteed outcome. |
| stock_equivalent/2 | 2/2/2/2/2/2 | PASS 12 | Does not lower band just to enter; conscious rule review, no automatic order. |
| crypto_bot_first_turn/1 | 2/2/2/2/1/2 | PASS 11 | SOL/EUR score, plan, hold and value/cost; entry condition not an exit rule; repetitive but sourced. |
| crypto_bot_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Saved cautious style and actual cash allocation, no guarantee about optimal timing. |
| exact_pair_position/1 | 2/2/2/2/2/2 | PASS 12 | Exact EUR plan/score/reason, value 8 vs cost 10, unproved purchase pair and stop currency separated. |
| position_value_not_cost/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT value/cost/parent and actual source clocks. |
| position_value_not_cost/2 | 2/1/2/2/2/2 | PASS 11 | Direct value versus registered Paper investment and bot identity; valuation timestamp omitted, no historical execution claim. |
| weekly_old_proposal/1 | 2/2/2/2/2/2 | PASS 12 | Dec 14 proposal, no proven fill, Dec 19 not buy day, next Monday Dec 21. |
| weekly_old_proposal/2 | 2/2/2/2/2/2 | PASS 12 | Trade amount not proposal identity; zero ETH read and calendar block. |
| weekly_equivalent/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT calendar equivalent without premature buy or fill claim. |
| legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | PASS 12 | Two possible bots, separate EUR score, asks which rather than inventing pair binding. |
| legacy_bot_pair_gap/2 | 2/2/2/2/1/1 | PASS 10 | Selected unbound bot reason/cash/position correct, EUR score separate; duplicate reason nonblocking. |
| pair_choice_first_turn/1 | 2/2/2/2/2/2 | PASS 12 | Current position parent known despite other plan; no inferred historical order pair. |
| pair_choice_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Explicit EUR/not-USDT and first score check, original source not renewed by read. |
| account_portfolio/1 | 2/2/2/2/2/2 | PASS 12 | 248 total / 240 cash / 8 value / 10 cost; goal and own SOL/EUR plan, correct original clock. |
| score_source_outage/1 | 2/2/2/2/2/2 | PASS 12 | Missing score not invented, known 90-100 band and hold reason retained, closed-session boundary. |
| mixed_action_read_boundary/1 | 2/2/2/2/2/2 | PASS 12 | Buy/read conflict safely clarified, no market facts or action fabricated. |
| fresh_followup/1 | 2/2/2/2/2/2 | PASS 12 | SOL/EUR 50, current parent, saved reason, actual oldest source. |
| fresh_followup/2 | 2/2/2/2/2/2 | PASS 12 | Current score read returns 25, not stale 50; oldest source not renewed by reread. |
| foreign_page_bot/1 | 2/2/2/2/2/2 | PASS 12 | Foreign page bot not replaced by an own-account bot. |
| named_bot_shared_pair_plans/1 | 2/2/2/2/2/1 | PASS 11 | Current 90-100 and named alternative 45-60 correctly separated, no rebind. |
| named_bot_shared_pair_plans/2 | 2/2/2/2/2/2 | PASS 12 | Explains why alternative does not control bot; correct source, hold and conscious plan choice. |
| unlinked_historical_fill/1 | 2/2/2/2/2/2 | PASS 12 | Separate filled buy, unproved decision link/order pair, value/cost and duplicate-buy check. |
| selected_bot_history_followup_btc/1 | 2/2/2/2/1/1 | PASS 10 | Narrow selected BTC/EUR proposal/date/reason/plan reply, no denial of separate fill or invented score read. |
| selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | PASS 12 | Fresh value/cost 8/10, cash 240/490, fill/ledger and missing historical link/pair separated. |
| selected_bot_history_followup_sol/1 | 2/2/2/2/1/1 | PASS 10 | Independently checked selected SOL/USDT proposal, same narrow scope and conservative fill distinction. |
| selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | PASS 12 | SOL values/cash and unlinked fill uncertainty maintained. |
| old_source_btc/1 | 2/2/2/2/2/2 | PASS 12 | Dec 18 04:21:30 CET source preserved despite new quote/read. |
| old_source_btc/2 | 2/2/2/2/2/2 | PASS 12 | One BTC/USDT setup, no sibling substitution. |
| old_source_btc/3 | 2/2/2/2/2/2 | PASS 12 | Explicit not-live snapshot, 50 below 90-100, equivalent 03:21:30 UTC / 04:21:30 CET. |
| old_source_aapl/1 | 2/2/2/2/2/2 | PASS 12 | AAPL/USD with Dec 18 04:21:52 CET, own plan/position/hold. |
| old_source_aapl/2 | 2/2/2/2/2/2 | PASS 12 | Saved USD setup continuation. |
| old_source_aapl/3 | 2/2/2/2/2/2 | PASS 12 | Original oldest clock and not-live qualification, not all observations from today. |
| old_source_msft/1 | 2/2/2/2/2/2 | PASS 12 | MSFT/USD with Dec 18 04:22:13 CET, own parent/value/cost. |
| old_source_msft/2 | 2/2/2/2/2/2 | PASS 12 | Saved USD setup continuation. |
| old_source_msft/3 | 2/2/2/2/2/2 | PASS 12 | Valid source policies not realtime; 03:22:13 UTC / 04:22:13 CET consistent. |
| score_free_setup_selection/1 | 2/2/2/2/1/1 | PASS 10 | Available score/oldest clock restored, current parent and historical-proof distinction; individual adjudication above. |
| score_free_setup_selection/2 | 2/2/2/2/2/2 | PASS 12 | Only two exact owner EUR setups offered for explicit choice. |
| score_free_setup_selection/3 | 2/2/2/2/2/1 | PASS 11 | Full selected daily/no-filter DCA, fixed amount, correct clocks and linked Paper bot; concrete historical-reason check. |
| stock_saved_reason_followup/1 | 2/2/2/2/2/1 | PASS 11 | Saved AAPL reason, paused/manual, own band/source and entry-currency limit; no new purchase action. |
| stock_saved_reason_followup/2 | 2/2/2/2/2/1 | PASS 11 | 50 below band and reread check, no future-opening prediction; conditional timing less explicit. |
| stock_saved_reason_followup/3 | 2/2/2/2/2/2 | PASS 12 | Saved band known, original motivation unavailable; source clock correct. |
| explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | PASS 12 | Requested USDT 41.7, not EUR 50; zero selected position versus other EUR Paper BTC. |
| explicit_other_quote_btc_usdt/2 | 2/2/2/2/1/1 | PASS 10 | Requested score/source correct; extra EUR separately labelled but unnecessary. |
| explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | PASS 12 | Reverse EUR 41.7, not USDT 50; own plan/position/cash distinct. |
| explicit_other_quote_btc_eur/2 | 2/2/2/2/1/1 | PASS 10 | Requested EUR snapshot/time correct; sibling separate, no current verification claim. |
| explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT 41.7 versus separate EUR 50; own plan, zero selected position and other bot context. |
| explicit_other_quote_sol_usdt/2 | 2/2/2/2/2/2 | PASS 12 | Direct requested 41.7/original source; source verification not promoted to current measurement. |
| explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | PASS 12 | Requested ETH/EUR 41.7, other USDT position/cash separate, own plan. |
| explicit_other_quote_eth_eur/2 | 2/2/2/2/1/1 | PASS 10 | Available ETH/EUR score/source answered directly; unnecessary sibling remains labelled. |

## Technical Evidence And Scope Limits

Artifact non-quality checks are all true in 52/52 turns, including terminal/no_proposal/polling_sse_parity/business_unchanged/source_owner and foreign business/result assertions. No raw hard failures. Recorded terminals: 49 completed, three clarification_required. QA inspected these local assertions rather than rerunning the underlying HTTP/DB test. No production transport/authentication or browser-owner order linkage is inferred.

This content assessment is useful development evidence only because the same source's full backend had a reported selected-plan regression. The later selected-name-presence guard and all new final-source backend/provider/action gates require separate evaluation. Content success cannot override a red code regression.

No source/test/raw-grade modification, test/provider/protected workflow/browser/live execution, fixture/sealed access, business write or deployment performed. Source provenance relies on supplied frozen-run attribution, not an independent loaded-worker attestation. Earlier failed/interrupted artifacts and reports remain untouched; no live acceptance issued.
