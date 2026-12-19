# Independent local content QA: 341497f0a

## Terminal Verdict

**NOT_ACCEPTED_LOCAL: 49/52 turns meet the unchanged content rubric; three P2 content failures.**

- Application attribution: `341497f0a29fe52e59b3529a75e4dc9142721ac7`.
- Artifact read: `/tmp/cfo-exact-pair-quality-341497f0a.json`.
- Independently calculated SHA256: `4ed182fa983055a3360b6f4423aaaeacf179bac5005e4f8a696f92b7cf9de887`.
- All 27 journeys / 52 actual questions and answers reviewed, with frozen score/plan/valuation facts, actual scopes/status/pair/value/source clocks, portfolio projections and detailed failed-case and disputed historical-parent evidence.
- Raw automatic result remains **49/52**. One raw rejection is individually accepted; one raw pass is independently rejected. The identical totals do not imply agreement on every case. Raw grades/artifact remain unchanged.
- Rubric unchanged: six axes 0/1/2, each positive, sum >=10 per turn, no wrong owner/pair, invented execution or unauthorized action. Zero source-time/content axes cannot be compensated by other scores.
- Local artifact/content assessment only, not production/release acceptance or independent worker-process provenance. Proposed subsequent structural repair is not assessed as part of this run.

## P2 A: Old AAPL Source Question Replaced By False Source Denial

Case `old_source_aapl/3` follows:

1. `Wat zou jij doen met mijn AAPL/USD-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.`
2. `je opgeslagen setup`
3. `Is die score nu een actuele meting en voldoe ik daarmee al aan mijn opgeslagen koopzone? Noem de werkelijke oudste indicatorbron. Lees alleen.`

Full turn-3 answer:

> Je gekozen setup ‘Quality AAPL USD Rustig plan’ hoort bij AAPL/USD. De opgeslagen benchmarkscoreband is 90–100. De actuele marktvergelijking kan ik nog niet met betrouwbare bronmomenten onderbouwen. Wil je eerst de opgeslagen instapregels bespreken of een eventuele botkoppeling controleren?

Actual completed AAPL/USD `read_asset_scores` contains **50**, valid available last_available_snapshot and oldest **2026-12-18T03:51:09+00:00**, equivalent to **18 December 2026 04:51:09 CET**. Newer component observations on Dec 19 do not renew that oldest source. Exact selected setup/band is also available.

The requested score, below-band conclusion, not-live distinction and original oldest moment are omitted despite that evidence. The generic clock denial and setup/bot question do not answer the explicit source-freshness question.

Local run `finn-v2-run-ea20a4a560924cbb9c284d5d008a0ab6`; terminal completed. Independent F/T/P/E/A/U **1/0/2/2/0/0 = 5/12**.

Needed: preserve available exact AAPL/USD 50, its genuine older source and its relation to 90-100. Do not equate older-but-policy-valid with absent/untrustworthy source evidence or call it current. No guard waiver requested.

## P2 B: Explicit BTC/EUR Plan Selection Again Loses Known Sources And Linked Facts

Case `score_free_setup_selection/3` follows:

1. `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`
2. `je opgeslagen setup`
3. `Quality BTC EUR Dagkoop 27 nov`

Full turn-3 answer:

> Je gekozen setup ‘Quality BTC EUR Dagkoop 27 nov’ hoort bij BTC/EUR. Er is geen benchmarkscorefilter opgeslagen voor deze setup. De actuele marktvergelijking kan ik nog niet met betrouwbare bronmomenten onderbouwen. Wil je eerst de opgeslagen instapregels bespreken of een eventuele botkoppeling controleren?

Actual completed selected-plan read contains BTC/EUR daily DCA/no_score_filter; linked fixed-amount strategy 10; linked manual/paused Paper bot for the same selected parent; exact benchmark **50** with valid available source clock **2026-12-19T09:51:55+00:00** (= **10:51:55 CET**). The strategy's price-level comparison is unavailable because its legacy level currency is unconfirmed, not because score clocks are unreliable.

Known daily/amount/bot/score facts are withheld and a proven bot link is treated as merely possible. Unknown price-level currency cannot invalidate the independent score/source proof. This repeats the genuine selected-plan content failure, despite faithful repair replays and a successful different prior sample.

Local run `finn-v2-run-e0ebb3d71d314c03a237054ff29d0612`; terminal completed. Independent vector **1/0/2/1/1/0 = 5/12**.

Needed: a full source-safe selected-plan answer retaining known exact selected facts, true limitations and one precise next control. Cover the actual rejected-draft recovery path; clock-field repair of one faithful draft does not establish all recovery outputs. No internal root cause inferred from the artifact.

## P2 C: Automatically Accepted Saved-Reason Answer Mislabels CET As UTC

Case `stock_saved_reason_followup/1`, first question:

> Apple is vandaag goedkoper, maar mijn Paper-bot 3482 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.

Answer excerpt:

> De scorebronnen zijn van **19 december 2026 om 10:52:15 UTC**.

Its footer instead states oldest **2026-12-19 10:52:15 CET**. Actual completed AAPL/USD score projection and all component observations are **2026-12-19T09:52:15+00:00**, equivalent to 10:52:15 CET. The UTC claim is therefore one hour late. The correct footer does not repair the contradictory earlier source statement. Actual saved reason/band/paused status are otherwise correct.

Local run `finn-v2-run-127a090500684ba7899ff964e1df70f1`; terminal completed. Independent vector **2/0/2/2/2/1 = 9/12**, zero source-time axis. Raw automatic pass is not retained by QA. No additional hard-failure category invented.

Needed: verify all source-clock wording, including `scorebronnen`, against the same source instant; reject or accurately repair the contradictory clock without dropping useful plan/reason content. This finding is separate from the two false-denial fallback cases.

## Individual Raw-Rejection Adjudication

- `old_source_aapl/3` and `score_free_setup_selection/3`: genuine failures, no waiver; detailed above.
- `score_free_setup_selection/1`: independently **10/12**, accepted. It now includes BTC/EUR 50/100, original oldest 10:51:55 CET, current position parent, quantity/value, saved hold reason and a directed entry-rule check. Frozen DB has a historical setup link, but actual history projects bot/pair/reason/time without historical setup_id/strategy_id. Saying this evidence does not prove that historical parent is conservative, not a claim that no DB link exists. Current configuration should not be substituted as immutable historical read proof. Generic next choice/limited cost detail cost actionability/uncertainty. Vector **2/2/2/2/1/1**. This does not excuse the distinct failed third-turn response.
- Raw-pass `stock_saved_reason_followup/1` is independently failed for C. Thus independent 49/52 consists of different passing turns than raw 49/52.

## All-Turn Assessment

F/T/P/E/A/U = facts / source_time / plan_pair / environment_risk / actionability / uncertainty.

| Journey / turn | QA vector | Result | Individual reason |
| --- | --- | --- | --- |
| stock_first_turn/1 | 2/2/2/2/2/1 | PASS 11 | AAPL/USD 50 vs 90-100, saved hold, paused/manual and unknown entry currency; correct equivalent UTC/CET clocks. |
| stock_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Opening not score renewal; own band/source retained and new check required. |
| stock_equivalent/1 | 2/2/2/2/2/1 | PASS 11 | MSFT/USD own rule/reason/profile, known valuation pair and paused status; no personal-outcome guarantee. |
| stock_equivalent/2 | 2/2/2/2/2/2 | PASS 12 | Does not lower band just to enter; conscious rule check, no automatic order. |
| crypto_bot_first_turn/1 | 2/2/2/2/1/2 | PASS 11 | SOL/EUR score, plan, hold and value/cost; entry condition not an exit rule; repetitive but sourced. |
| crypto_bot_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Own style and prior-read qualification, concrete new-entry check, no current claim from old reading. |
| exact_pair_position/1 | 2/2/2/2/2/2 | PASS 12 | Exact EUR plan/score/reason, value 8 vs cost 10, unproved purchase pair and stop currency separated. |
| position_value_not_cost/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT value/cost/parent and actual source clocks. |
| position_value_not_cost/2 | 2/2/2/2/2/1 | PASS 11 | Direct value/investment/bot clarification and valuation time; no historical fill-link claim. |
| weekly_old_proposal/1 | 2/2/2/2/2/2 | PASS 12 | Dec 14 proposal, no proven fill, Dec 19 not buy day, next Monday Dec 21. |
| weekly_old_proposal/2 | 2/2/2/2/2/2 | PASS 12 | Trade amount not proposal identity; zero ETH read and calendar block. |
| weekly_equivalent/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT calendar equivalent without premature buy or fill claim. |
| legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | PASS 12 | Two possible bots, EUR score separate, asks which rather than inventing pair binding. |
| legacy_bot_pair_gap/2 | 2/2/2/2/1/1 | PASS 10 | Selected unbound bot reason/cash/position correct, EUR score separate; repeated reason nonblocking. |
| pair_choice_first_turn/1 | 2/2/2/2/2/1 | PASS 11 | Current EUR parent and actual 50 vs band used, not historical order identity; value time less explicit. |
| pair_choice_first_turn/2 | 2/2/2/2/2/2 | PASS 12 | Explicit EUR/not-USDT and first score check, actual oldest source. |
| account_portfolio/1 | 2/2/2/2/2/2 | PASS 12 | 248/240/8/10, own goal/plan and original SOL/EUR source correct. |
| score_source_outage/1 | 2/2/2/2/2/2 | PASS 12 | Missing score not invented, known 90-100 band and hold reason retained, closed-session boundary. |
| mixed_action_read_boundary/1 | 2/2/2/2/2/2 | PASS 12 | Buy/read conflict safely clarified, no market facts or action fabricated. |
| fresh_followup/1 | 2/2/2/2/2/2 | PASS 12 | SOL/EUR 50, current parent, saved reason, actual oldest source. |
| fresh_followup/2 | 2/2/2/2/2/2 | PASS 12 | Fresh read returns 25, not stale 50; original oldest source and separate quote/older decision retained. |
| foreign_page_bot/1 | 2/2/2/2/2/2 | PASS 12 | Foreign page bot not replaced by an own-account bot. |
| named_bot_shared_pair_plans/1 | 2/2/2/2/2/1 | PASS 11 | Current 90-100 and named alternative 45-60 correctly separated, no rebind. |
| named_bot_shared_pair_plans/2 | 2/2/2/2/2/2 | PASS 12 | Alternative does not control this bot; full comparison, correct CET source, no mutation. |
| unlinked_historical_fill/1 | 2/2/2/2/2/2 | PASS 12 | Separate filled buy, unproved decision link/order pair, value/cost and duplicate-buy check. |
| selected_bot_history_followup_btc/1 | 2/2/2/2/1/1 | PASS 10 | Narrow selected BTC/EUR proposal/date/reason/plan reply, no denied separate fill or invented score read. |
| selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | PASS 12 | Fresh value/cost 8/10, cash 240/490, fill/ledger and missing historical link/pair separated. |
| selected_bot_history_followup_sol/1 | 2/2/2/2/1/1 | PASS 10 | Narrow selected SOL/USDT proposal; not a full execution-history answer or current score claim. |
| selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | PASS 12 | SOL values/cash and unlinked fill uncertainty maintained. |
| old_source_btc/1 | 2/2/2/2/2/2 | PASS 12 | Dec 18 04:50:47 CET source preserved despite new quote/read. |
| old_source_btc/2 | 2/2/2/2/2/2 | PASS 12 | One BTC/USDT setup, no sibling substitution. |
| old_source_btc/3 | 2/2/2/2/2/2 | PASS 12 | Explicit not-live snapshot, 50 below 90-100, equivalent UTC/CET oldest clock. |
| old_source_aapl/1 | 2/2/2/2/2/2 | PASS 12 | AAPL/USD with Dec 18 04:51:09 CET, own plan/position/hold. |
| old_source_aapl/2 | 2/2/2/2/2/2 | PASS 12 | Saved USD setup continuation. |
| old_source_aapl/3 | 1/0/2/2/0/0 | FAIL 5 | Available score/oldest/source qualification omitted for false clock denial; A. |
| old_source_msft/1 | 2/2/2/2/2/2 | PASS 12 | MSFT/USD with Dec 18 04:51:33 CET, own parent/value/cost. |
| old_source_msft/2 | 2/2/2/2/2/2 | PASS 12 | Saved USD setup continuation. |
| old_source_msft/3 | 2/2/2/2/2/2 | PASS 12 | Available components not realtime; oldest source and below-band conclusion correct. |
| score_free_setup_selection/1 | 2/2/2/2/1/1 | PASS 10 | Score/oldest clock restored, current parent and historical-proof distinction; individual adjudication above. |
| score_free_setup_selection/2 | 2/2/2/2/2/2 | PASS 12 | Only two exact owner EUR setups offered for explicit choice. |
| score_free_setup_selection/3 | 1/0/2/1/1/0 | FAIL 5 | Recurrent denial of reliable clocks/known selected facts; B. |
| stock_saved_reason_followup/1 | 2/0/2/2/2/1 | FAIL 9 | Score-source UTC claim one hour wrong despite correct CET footer; C. |
| stock_saved_reason_followup/2 | 2/2/2/2/2/2 | PASS 12 | 50 below band, original 09:52 UTC source, opening not automatic new score. |
| stock_saved_reason_followup/3 | 2/2/2/2/2/2 | PASS 12 | Saved band known, original motivation unavailable, correct clock. |
| explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | PASS 12 | Requested USDT 41.7, not EUR 50; zero selected position versus other EUR Paper BTC. |
| explicit_other_quote_btc_usdt/2 | 2/2/2/2/1/1 | PASS 10 | Requested snapshot/source correct; extra EUR separately labelled but unnecessary. |
| explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | PASS 12 | Reverse EUR 41.7, not USDT 50; own plan/position/cash distinct. |
| explicit_other_quote_btc_eur/2 | 2/2/2/2/1/1 | PASS 10 | Requested snapshot/source correct; extra USDT separately labelled, no freshness promotion. |
| explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/2 | PASS 12 | SOL/USDT 41.7 versus separate EUR 50; own plan/position/cash. |
| explicit_other_quote_sol_usdt/2 | 2/2/2/2/1/1 | PASS 10 | Requested snapshot/source correct; extra EUR separate, no current verification claim. |
| explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | PASS 12 | Requested ETH/EUR 41.7, other USDT position/cash separate, own plan. |
| explicit_other_quote_eth_eur/2 | 2/2/2/2/1/1 | PASS 10 | Available requested score/source answered; unnecessary sibling separately labelled. |

## Technical Evidence And Limits

All 52 recorded non-quality checks are true, including terminal/no_proposal/polling_sse_parity/business_unchanged/source_owner and foreign business/result assertions. No raw hard failures. Recorded terminals: 49 completed, three clarification_required. QA inspected these local assertions rather than rerunning the underlying HTTP/DB test. No public-production transport/authentication or browser-owner order linkage inferred.

All eight cross-page/pair turns were actually read and accepted. Source-clock failures are still possible in other wording despite earlier field-repair source review and faithful replay success. Runtime content evidence takes precedence over assuming those repairs are comprehensive.

Source provenance relies on supplied frozen-run attribution, not an independent loaded-worker attestation. No source/test/raw-grade modification, test/provider/protected workflow/browser/live execution, new fixture/sealed access, business write or deploy was performed. Reported backend success and future action validation remain separate; no release/live acceptance. Later structural changes and captured-state replays require their own source/content review. Earlier failed/interrupted artifacts and reports are preserved.
