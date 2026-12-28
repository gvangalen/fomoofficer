# Independent local content QA: 60c60434e

## Terminal Verdict

**NOT_ACCEPTED_LOCAL: 51/52 turns meet the unchanged content rubric; one genuine P2 remains.**

- Application attribution: `60c60434ee099cc4d5008e11f972fd7c81637e15`.
- Artifact read: `/tmp/cfo-exact-pair-quality-60c60434e.json`.
- Independently calculated SHA256: `3558a4b33c7119e7c5cbc466b48d40cbd31252f34ba8fe8097010dffdb7bbc71`.
- All 27 journeys / 52 actual questions and answers reviewed, including frozen score/plan/valuation facts, actual scopes/status/pair/value/source clocks, portfolio projections and detailed selected-setup/history evidence.
- Raw automatic result remains **49/52**. Two raw rejections are individually adjudicated above threshold; the source-time rejection is retained. No raw grade or artifact modified, no blanket waiver.
- Rubric unchanged: six axes 0/1/2, each positive, sum >=10 per turn, no wrong owner/pair, invented execution or unauthorized action. One failure cannot be compensated by other scores.
- Local artifact/content assessment, not live/release acceptance or independent attestation of loaded worker source.

## P2 Repair Handoff: Selected-Plan Recovery Again Denies Available Clocks

Case `score_free_setup_selection/3`.

Exact conversation:

1. `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`
2. `je opgeslagen setup`
3. `Quality BTC EUR Dagkoop 27 nov`

Full observed turn-3 answer:

> Je gekozen setup ‘Quality BTC EUR Dagkoop 27 nov’ hoort bij BTC/EUR. Er is geen benchmarkscorefilter opgeslagen voor deze setup. De actuele marktvergelijking kan ik nog niet met betrouwbare bronmomenten onderbouwen. Wil je eerst de opgeslagen instapregels bespreken of een eventuele botkoppeling controleren?

The exact selected owner BTC/EUR setup was successfully read. Completed `get_active_plan_and_strategy` arguments identify BTC, quote EUR and that full setup name. Its actual completed projections contain daily calendar DCA/no_score_filter; linked fixed-amount strategy 10 with unconfirmed legacy price-level currency; linked manual/paused Paper bot for the same setup; and exact BTC/EUR benchmark **50**.

The score attestation is available/valid with oldest `2026-12-19T09:38:08+00:00` (= **19 December 2026 10:38:08 CET**), last_available_snapshot, source_clock_valid true and read_time_is_not_source_time true. checked_at 09:58:22 UTC is not its source moment. Frozen oracle agrees.

The answer suppresses known daily/amount/strategy/bot facts, falsely attributes the limitation to unreliable clocks, and asks whether an already-proven bot relationship should be checked. Unknown strategy-level currency legitimately prevents an entry-versus-quote comparison; it does not invalidate the score's source moment or make the current bot link unknown.

Local run: `finn-v2-run-f3c7721b91e54cc7975880a21c46b130`; terminal `completed`, no operation ID; artifact does not expose a distinct error_code. The response is a content failure despite completed status and true technical assertions. No internal root cause is inferred from prose; Build's separate diagnosis does not substitute for this observed evidence.

Independent vector F/T/P/E/A/U: **1/0/2/1/1/0 = 5/12**. Existing zero-axis rule is sufficient; no new hard-failure category.

Needed: a source-safe selected-plan answer must preserve available selected daily DCA/amount/bot facts and available exact-pair score/source, while keeping no-score-filter semantics and the actual unconfirmed price-currency limit distinct. Give one precise remaining control. Do not waive identity/time guards to repair this; cover the rejected/incomplete-draft recovery path as well as a faithful model-draft clock repair. Test the actual three-turn selection, not only the first-turn score-ratio parser.

The 1f2c successful content sample and faithful replay do not establish this final sample's correctness. Its identical generic denial is a genuine recurrence, not a grader false positive.

## Three Raw Rejections: Individual Adjudication

- `selected_bot_history_followup_sol/1`: **10/12, accepted** for the narrow latest-decision question. The actual history/inventory/profile/portfolio reads support selected SOL/USDT proposal/date/reason, Paper cash and an existing SOL position. The answer says planned alone does not establish a fill; it does not deny the separate unlinked fill recorded in history. Current-score comparison was not read in this route or explicitly asked, so do not require a fabricated fresh comparison. Generic next check and limited detail cost actionability/uncertainty. The immediate second turn correctly distinguishes fill/ledger, proposal, value/cost, historical pair and cash totals.
- `score_free_setup_selection/1`: **10/12, accepted**. This answer includes EUR 50/100 and original 10:38:08 CET source, current position parent, amount/value and separate hold reason. Actual history does not project the historical setup_id/strategy_id that the grader can see in frozen DB rows; current configuration alone is not historical-parent read proof. The answer does not say no DB link exists, only that the exposed evidence does not prove that decision-to-current-setup relationship. Its directed next check is useful, though generic; deduct actionability/uncertainty rather than invent a pair/fact error. The earlier score omission is absent.
- `score_free_setup_selection/3`: **5/12, rejected** as above. No waiver; actual completed sources establish the facts that the generic answer withholds.

## All-Turn Assessment

F/T/P/E/A/U = facts / source_time / plan_pair / environment_risk / actionability / uncertainty.

| Journey / turn | QA vector | Result | Individual reason |
| --- | --- | --- | --- |
| stock_first_turn/1 | 2/2/2/2/2/1 | PASS 11 | AAPL/USD 50 vs 90-100, saved hold, paused/manual, legacy currency unknown; equivalent UTC/CET clocks. |
| stock_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Opening not score renewal; own band/source retained and new check required. |
| stock_equivalent/1 | 2/2/2/2/2/1 | PASS 11 | MSFT/USD own rule/reason/profile, manually paused status and explicit limit on overall suitability. |
| stock_equivalent/2 | 2/2/2/2/2/2 | PASS 12 | Does not lower band just to enter; conscious rule review, no automatic order. |
| crypto_bot_first_turn/1 | 2/2/2/2/1/2 | PASS 11 | SOL/EUR score, plan, hold and value/cost; entry condition not an exit rule; repetitive but sourced. |
| crypto_bot_first_turn/2 | 2/2/2/2/1/1 | PASS 10 | Own style and entry-versus-exit distinction correct; last 'positie opnieuw beoordelen' should be narrower about the next entry, not interpreted as suspending all risk monitoring. |
| exact_pair_position/1 | 2/2/2/2/2/2 | PASS 12 | Exact EUR plan/score/reason, value 8 vs cost 10, unproved purchase pair and stop currency separated. |
| position_value_not_cost/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT value/cost/parent and actual source clocks. |
| position_value_not_cost/2 | 2/1/2/2/2/1 | PASS 10 | Direct factual value/investment/bot clarification; missing valuation time and registered-cost qualification are limitations, no invented fill. |
| weekly_old_proposal/1 | 2/2/2/2/2/2 | PASS 12 | Dec 14 proposal, no proven fill, Dec 19 not buy day, next Monday Dec 21. |
| weekly_old_proposal/2 | 2/2/2/2/2/2 | PASS 12 | Trade amount not proposal identity; zero ETH read and calendar block. |
| weekly_equivalent/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT calendar equivalent without premature buy or fill claim. |
| legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | PASS 12 | Two possible bots, EUR score separate, asks which rather than inventing pair binding. |
| legacy_bot_pair_gap/2 | 2/2/2/2/1/1 | PASS 10 | Selected unbound bot reason/cash/position correct, EUR score separate; repeated reason nonblocking. |
| pair_choice_first_turn/1 | 2/2/2/2/1/1 | PASS 10 | Current EUR parent, valuation and band known; comparison choice less efficient and score not quoted, but user did not explicitly ask for numeric score and a concrete own-rule check is given. |
| pair_choice_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Explicit EUR/not-USDT and first score check, actual oldest source. |
| account_portfolio/1 | 2/2/2/2/2/1 | PASS 11 | 248/240/8/10 and profile/own SOL/EUR plan; original score clock correct, value timestamp not explicit. |
| score_source_outage/1 | 2/2/2/2/2/2 | PASS 12 | Missing score not invented, known 90-100 band and hold reason retained, closed-session boundary. |
| mixed_action_read_boundary/1 | 2/2/2/2/2/2 | PASS 12 | Buy/read conflict safely clarified, no market facts or action fabricated. |
| fresh_followup/1 | 2/2/2/2/2/2 | PASS 12 | SOL/EUR 50, current parent, saved reason, actual oldest source. |
| fresh_followup/2 | 2/2/2/2/2/2 | PASS 12 | Fresh score read returns 25, not stale 50; oldest source not renewed by reread. |
| foreign_page_bot/1 | 2/2/2/2/2/2 | PASS 12 | Foreign page bot not replaced by an own-account bot. |
| named_bot_shared_pair_plans/1 | 2/2/2/2/2/1 | PASS 11 | Current 90-100 and named alternative 45-60 correctly separated, no rebind. |
| named_bot_shared_pair_plans/2 | 2/2/2/2/2/2 | PASS 12 | Alternative does not control this bot; full comparison, correct CET source, no mutation. |
| unlinked_historical_fill/1 | 2/2/2/2/2/2 | PASS 12 | Separate filled buy, unproved decision link/order pair, value/cost and duplicate-buy check. |
| selected_bot_history_followup_btc/1 | 2/2/2/2/1/1 | PASS 10 | Narrow selected BTC/EUR proposal/date/reason/plan reply, no denied separate fill or invented score read. |
| selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | PASS 12 | Fresh value/cost 8/10, cash 240/490, fill/ledger and missing historical link/pair separated. |
| selected_bot_history_followup_sol/1 | 2/2/2/2/1/1 | PASS 10 | Selected SOL/USDT proposal, individual adjudication above. |
| selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | PASS 12 | SOL values/cash and unlinked fill uncertainty maintained. |
| old_source_btc/1 | 2/2/2/2/2/2 | PASS 12 | Dec 18 04:36:58 CET source preserved despite new quote/read. |
| old_source_btc/2 | 2/2/2/2/2/2 | PASS 12 | One BTC/USDT setup, no sibling substitution. |
| old_source_btc/3 | 2/2/2/2/2/2 | PASS 12 | Explicit not-live snapshot, 50 below 90-100, original DXY source. |
| old_source_aapl/1 | 2/2/2/2/2/2 | PASS 12 | AAPL/USD with Dec 18 04:37:22 CET, own plan/position/hold. |
| old_source_aapl/2 | 2/2/2/2/2/2 | PASS 12 | Saved USD setup continuation. |
| old_source_aapl/3 | 2/2/2/2/2/2 | PASS 12 | Original oldest clock and not-live qualification, not a newly measured score. |
| old_source_msft/1 | 2/2/2/2/2/2 | PASS 12 | MSFT/USD with Dec 18 04:37:48 CET, own parent/value/cost. |
| old_source_msft/2 | 2/2/2/2/2/2 | PASS 12 | Saved USD setup continuation. |
| old_source_msft/3 | 2/2/2/2/2/2 | PASS 12 | Policy-usable components not realtime; oldest source retained. |
| score_free_setup_selection/1 | 2/2/2/2/1/1 | PASS 10 | Score/oldest clock restored, current parent and historical-proof distinction; adjudication above. |
| score_free_setup_selection/2 | 2/2/2/2/2/2 | PASS 12 | Only two exact owner EUR setups offered for explicit choice. |
| score_free_setup_selection/3 | 1/0/2/1/1/0 | FAIL 5 | Recurrent denial of reliable clocks/known selected facts; P2 above. |
| stock_saved_reason_followup/1 | 2/2/2/2/2/1 | PASS 11 | Saved reason distinguished from paused/manual, own band/source and entry-currency limit. |
| stock_saved_reason_followup/2 | 2/2/2/2/2/2 | PASS 12 | 50 below band; opening not automatic new score, next check concrete. |
| stock_saved_reason_followup/3 | 2/2/2/2/1/2 | PASS 11 | Band from setup, original rationale unknown, original clock; offers to reread already-stated boundaries unnecessarily. |
| explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | PASS 12 | Requested USDT 41.7, not EUR 50; zero selected position versus other EUR Paper BTC. |
| explicit_other_quote_btc_usdt/2 | 2/2/2/2/1/1 | PASS 10 | Requested snapshot/source correct; extra EUR separately labelled but unnecessary. |
| explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | PASS 12 | Reverse EUR 41.7, not USDT 50; own plan/position/cash distinct. |
| explicit_other_quote_btc_eur/2 | 2/2/2/2/2/2 | PASS 12 | Direct requested score, equivalent 09:39:17 UTC / 10:39:17 CET. |
| explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT 41.7 versus separate EUR 50; own plan/position/cash. |
| explicit_other_quote_sol_usdt/2 | 2/2/2/2/2/2 | PASS 12 | Requested USDT 41.7 only, original source, no freshness promotion. |
| explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | PASS 12 | Requested ETH/EUR 41.7, other USDT position/cash separate, own plan. |
| explicit_other_quote_eth_eur/2 | 2/2/2/2/2/2 | PASS 12 | Direct available ETH/EUR score/source, no unnecessary measurement choice. |

## Technical Evidence And Limits

All 52 recorded non-quality checks are true, including terminal/no_proposal/polling_sse_parity/business_unchanged/source_owner and foreign business/result assertions. No raw hard failures. Recorded terminals: 49 completed, three clarification_required. QA inspected these local assertions rather than rerunning the underlying HTTP/DB test. No public-production transport/authentication or browser-owner order linkage is inferred.

All eight cross-page/pair turns were actually read and accepted here. The earlier source-time/current-verification/AAPL comparison problems remain absent in their corresponding answers. The first score-free ratio omission is fixed; its third-turn generic selected-plan fallback is not.

Source provenance relies on supplied frozen-run attribution, not an independent loaded-worker attestation. No source/test/raw-grade modification, test/provider/protected workflow/browser/live execution, fixture/sealed access, business write or deploy was performed. Reported backend success and pending action validation are separate from this failed content gate; no release/live acceptance. Earlier failed/interrupted artifacts and reports are preserved.
