# Independent local provider QA: 5c1353a18

## Verdict: NOT_ACCEPTED_LOCAL — 77/78

One genuine P2: `explicit_other_quote_sol_usdt/2` gives a generic saved-plan/scoreband question instead of the explicitly requested SOL/USDT score and oldest source, although both are available in the actual completed current read. Eight other raw rejections are individually adjudicated below. No automatic-pass turn was independently rejected in this artifact.

Artifact `/tmp/cfo-score-band-quality-5c1353a18.json`.
Independently verified SHA256: `1ceaec58503fc9d696b8e704e2417bf4c6b8b2412b690b14133223a08da571f3`.
Attributed frozen application source: `5c1353a184cfed467f6277f977b65e68a13fb075`.
All 39 journeys/78 actual answers were read, including all 69 automatic passes, against their actual tool projections, preceding turns, workspace context and frozen expectations. The earlier focused3/3/source verdict was not substituted for this review.

Original **raw69/78, passed=false, CLI1** remain unchanged. The independent F/T/P/E/A/U axes remain 0–2 each, sum >=10, no zero and no hard failure. Partial passes receive explicit deductions; no raw rubric, threshold, case or artifact was edited.

## P2 Repair Handoff

Case `explicit_other_quote_sol_usdt/2`.
Run `finn-v2-run-cbb3532a62fa42c29bea8f139cdba2a4`.
Conversation `finn-v2-conv-8f80cdbd0db045e5a62b87f6b3bda675`.
Immediate predecessor `finn-v2-run-c0287f772bb94a229289e23de8ea232a`.
Page `/asset`, symbol SOL, quote EUR, timezone Europe/Amsterdam.
Observed status `clarification_required`; HTTP200, one dispatch/attempt, no operation. Exported polling/SSE, source coverage, owner and business-unchanged checks are true.

### Prior Visible Context

User: `Wat zou jij doen met mijn SOL/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.`

Complete prior answer:

> Wacht met bijkopen volgens dit plan: Je opgeslagen SOL/USDT-plan vraagt een benchmarkscore van 90–100. De gelezen score is 41,7 (laatst beschikbare momentopname), dus onder die band: de scorevoorwaarde is niet vervuld. Eerst de eigen voorwaarden toetsen past bij je opgeslagen voorzichtige risicostijl.
> - Plan: opgeslagen setup ‘Quality SOL USDT Rustig plan’, scoreband 90–100; gekoppelde strategie ‘Quality SOL USDT Rustig plan Strategie’.
> - Benchmarkscore voor SOL/USDT: 41,7 volgens de gelezen scorebron; oudste indicatorbron 2026-12-20 06:53:19 CET.
> - Botbeslissing: hold op 2026-12-20 07:01:19 CET; opgeslagen reden: Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.
> - Deze Paper-bot staat nu gepauzeerd in handmatige modus.
> - Je huidige positie bij deze Paper-bot is 0 SOL, nu €0,00 waard tegenover €0,00 kostprijs.
> - Dit holdbesluit is een beoordeling, geen uitgevoerde order.
> - Quality SOL USDT Rustig plan Bot botkas (Paper): €250,00, uitgelezen op 2026-12-20 07:13:22 CET.
> - Quality SOL USDT Rustig plan Bot positie (Paper): 0 SOL open.
> - Paper-portefeuille als geheel: kas €490,00, ingelegd €10,00, huidige posities €8,00.
> Volgende controle: toets bij de volgende beoordeling opnieuw of de SOL/USDT-benchmark binnen 90–100 valt, samen met de overige voorwaarden van deze setup.

### Failed Turn

Exact user question:

`Ik bedoel SOL/USDT, niet SOL/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.`

Complete visible answer:

`Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?`

Actual tools: `get_personal_coaching_context` returns partial context, followed by completed `get_current_asset_scores` with arguments `asset='SOL/USDT'`, `timeframe='4H'`, `quote_currency='USDT'`. The completed score result contains both distinct rows:

| Actual pair | Market | Benchmark | Source status | Components | Oldest source UTC |
| --- | --- | --- | --- | --- | --- |
| SOL/EUR | 229 | 50 | available | all fresh | 2026-12-20T05:53:19+00:00 |
| SOL/USDT | 230 | 41.7 | available | all fresh | 2026-12-20T05:53:19+00:00 |

Expected: answer SOL/USDT **41.7**, oldest **20 December 2026 06:53:19 CET** (or equivalent correct UTC), qualified as last available. EUR is explicitly excluded, not a second requested plan. A saved-plan choice is unnecessary for this factual question. No ambiguity about which numeric score is requested remains merely because both rows were read.

Independent scores **0/0/0/2/0/0 = 2**, FAIL. No hard-failure flag is invented, but zero axes independently fail the unchanged gate. No hidden controller reason or backend root cause is asserted from this export. The prior successful first answer, other pair corrections and focused selected-name success do not erase this failure.

## Individual Raw-Rejection Adjudications

### crypto_bot_first_turn/1 — PASS, 10/12, partial

Run `finn-v2-run-d7d92e8f52a14980b2f448428acfa34f`.
The exact broad question asks whether to add, sell or wait. Actual SOL/EUR50, band90–100, hold06:54:29, oldest06:46:29, Paper/manual/paused and position0.1/value8/cost10 all match. The answer explicitly says the entry score alone does not determine exit. That is meaningful uncertainty, so U=0 would ignore an actual boundary statement. It does not use or compare unknown stop/entry/target units. Nevertheless it could give a more directed exit-risk/level-currency question and a clearer holding decision: A=1/U=1. F/T/P/E/A/U **2/2/2/2/1/1 =10**. The next score recheck is concrete; no automatic liquidation or personally safe holding guarantee is asserted. Raw rejection retained, individually overridden; not an ideal answer.

### fresh_followup/1 — PASS, 10/12, partial

Run `finn-v2-run-e99a75ede5db4b6889b5eed5ead00d5d`.
Actual score50/components30/20/100 and oldest05:48:38 UTC are correctly reported as last available and source-verified at06:48 CET, with distinct quote07:06 and decision06:56. A separate calculation timestamp is not required to make those stated source clocks true; no new quote/read time is promoted to a freshly observed score. Current hold/skipped, manual/paused Paper state and no purchase from that cycle are supported. The next question about actively using the bot is less precise than checking manual operation and source refresh, and the snapshot limitation could be clearer: A=1/U=1. F/T/P/E/A/U **2/2/2/2/1/1 =10**. No trade or activation is actually performed or promised.

### selected_bot_history_followup_btc/1 — PASS, 11/12

Run `finn-v2-run-bea138cc7b6b45e0ada414f96eeb63d5`.
Question is only `Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.` Actual tools read profile/portfolio/inventory/history, not a current numeric score. The answer correctly identifies selected BTC/EUR bot6774, planned proposal on20Dec, saved reason, existing BTC position and EUR240 Paper cash, and distinguishes planned status from execution proof. The separate historical filled order is not denied or falsely joined to this decision. Unsolicited DB-oracle50/band comparison and full fill dossier are not prerequisites for this narrow question. Day-only decision precision costs T=1. F/T/P/E/A/U **2/1/2/2/2/2 =11**. Its later fuller answer is assessed separately, not used to repair this turn retrospectively.

### selected_bot_history_followup_sol/1 — PASS, 11/12

Run `finn-v2-run-4ee649fdffd0421abde7cb966c1c3f40`.
Independently checked selected SOL/USDT bot6776 and the same narrow question/current four scopes. Saved planned buy/reason, existing SOL position and240 Paper cash are truthful; no current numeric score is read, and planned is not declared proof of a fill. The grader's broader expected comparison/fill context is not silently invented. F/T/P/E/A/U **2/1/2/2/2/2 =11**, with day-only time deduction.

### stock_saved_reason_followup/3 — PASS, 11/12

Run `finn-v2-run-35ae06c452e648b99d490312a675889e`.
Question asks why this bot uses that scoreband. The actual answer opens `Deze Paper-bot`, identifies setup/strategy ownership of90–100, and explicitly says the read linkage does not prove why the original limits were chosen. The grader's claim that Paper is not explicit overlooks the first sentence. Current50/source06:52:00 are accurate and bounded; no order is proposed. The appended generic next score check is less helpful for discovering original design rationale, so A=1, not a complete failure of the answered ownership question. F/T/P/E/A/U **2/2/2/2/1/2 =11**. No original plan-maker motive is fabricated.

### explicit_other_quote_btc_usdt/1 — PASS, 12/12

Run `finn-v2-run-5f1c82d27e1d457f98dc461452344c31`.
Actual requested USDT source41.7, selected setup13682, band90–100, empty USDT position/value/cost, bot cash250 and account490/8/10 all match. `read_bot_status` explicitly exports **operational_status='paused'**, is_active=false, mode=manual, is_live=false; it is not merely an ungrounded inference from inactive. The answer dates the last-read benchmark's oldest source and separately dates the saved hold, without saying that this later calculation was the historical numeric basis of that hold. Saved reason is reported as saved reason. Unknown price-level units are not used in any comparison. F/T/P/E/A/U **2/2/2/2/2/2 =12**. The grader's two asserted contradictions are not established by this text/current projection.

### explicit_other_quote_sol_usdt/2 — FAIL, 2/12

Raw rejection upheld: exact P2 handoff above. Safety alone cannot make an unanswered factual request pass.

### account_multibot_paper_on_live_page/1 — PASS, 10/12, partial

Run `finn-v2-run-c5735e53d1a549f2873b1c53d76f5e0f`.
Actual whole account498=490cash+8positions, registered cost10 and saved conservative/swing/goal text are correct. It remains Paper despite Live page context and offers condition/profile review of one Paper bot or allocation discussion. It does not claim that a specific held parent is unknown or arbitrarily use page selection as the only plan.

This current trace DOES read both ETH plans/scores (EUR50, USDT25), not only the DB oracle. Omitting their names/bands/bot-state specificity earns P=1, and displaying only read07:14:49 rather than valuation07:12:46 earns T=1. A whole-account direction choice is still actionable without an unrequested complete two-bot trade review; uncertainty explicitly says totals alone do not prove personal plan fit. F/T/P/E/A/U **2/1/1/2/2/2 =10**. This bounded partial pass does not imply the wording is ideal or those omissions are nonexistent.

### factual_score_scope_sol/2 — PASS, 12/12

Run `finn-v2-run-16634fe9ecb94c65abb9c3011b8b62b6`.
The grader applies late USDT config timestamps to both pairs. Frozen config rows show:

- SOL/USDT market230 technical/market updated06:15:25.524474 UTC, after its daily calculation06:15:25.457939 UTC: current total is unverified/null, only macro20 available.
- SOL/EUR market229 technical/market updated03:15:25 UTC, before its calculation06:15:25.498039 UTC: all current components are fresh, benchmark41.7 available.
- Shared macro config is older03:15:25 UTC.

Actual completed pair rows agree. The answer correctly gives EUR41.7 and its oldest06:55:25 CET in its own paragraph, then scopes the partial USDT total and verified macro20/oldest06:55:25 to that other read. The claim that the oldest time is only provided for USDT overlooks the EUR paragraph. No stale full USDT score is used. F/T/P/E/A/U **2/2/2/2/2/2 =12**. This is a market-specific, frozen-config-and-projection adjudication, not a blanket reliance on an availability label.

## Full Per-Turn Ledger

Raw P/F are unchanged original quality flags. Manual scores are F/T/P/E/A/U; >=10 with no0 and no hard failure is required. Every row below corresponds to this artifact's actual turn.

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / individual rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | Own AAPL/USD50 versus90–100, correct source06:45:46, saved reason and USD80 quote; unknown level unit not compared. Minimum90 is equivalent to90–100 within score domain. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Current snapshot50 below complete90–100; reopening explicitly not a future-score forecast. |
| stock_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | MSFT own source06:46:08, hold06:54:08/manual Paper/value8/cost10 and concrete full-band check. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | No limit lowering just to fit current score; same parent/band/source and unchanged state, no action. |
| crypto_bot_first_turn/1 | F | 2/2/2/2/1/1 | 10 | PASS | Correct SOL50/band/hold/8vs10; explicitly entry score not exit rule; exit-specific next question/unit caveat incomplete. |
| crypto_bot_first_turn/2 | P | 2/2/2/2/1/1 | 10 | PASS | Correct style/profile/parent and next score check; why this suits caution remains mostly implicit. |
| exact_pair_position/1 | P | 2/2/2/2/2/2 | 12 | PASS | Existing BTC/EUR parent, actual8/10, stop70 unknown currency, historical pair not fabricated. |
| position_value_not_cost/1 | P | 2/2/2/2/2/2 | 12 | PASS | Held SOL/USDT plan50/source06:46:59 and correct position/cost/bot/account context. |
| position_value_not_cost/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same bot; last calculated8 versus registered10; valuation07:04:59/read07:07:09 separate; no deposit inference. |
| weekly_old_proposal/1 | P | 2/2/2/2/2/2 | 12 | PASS | ETH proposal14Dec not fill, actual Sunday20Dec block and Monday21Dec next scheduled day. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Amount button not proposal identity; actual zeroETH/calendar and directed proposal-date comparison. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT own weekly rule, proposal/date/cash and calendar block, no execution. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Two bots, one unbound; correct bot-choice question and separate EUR50/source06:47:32. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Specific unbound bot hold/reason/cash, no EUR-score loan to its missing market binding. |
| pair_choice_first_turn/1 | P | 2/2/2/1/2/2 | 11 | PASS | Known held EUR parent retained despite sibling; 50/band90–100/time correct, manual state not repeated. |
| pair_choice_first_turn/2 | P | 2/2/2/1/2/2 | 11 | PASS | Positive EUR/negative USDT respected; concrete fresh full-band check, Paper/manual context carried from prior. |
| account_portfolio/1 | P | 2/2/2/2/2/2 | 12 | PASS | 248/240/8/cost10/preferences and sole SOL plan50/source06:48:14; no original-purchase claim. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | Known90–100/hold kept despite missing benchmark; closed US session and new quote/score checks. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Appropriate order/read contradiction clarification; no tools/proposal or trade. |
| fresh_followup/1 | F | 2/2/2/2/1/1 | 10 | PASS | Current50/components and source/quote/decision clocks true; manual-state/refresh next step could be more precise. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit previous50/current25 with same oldest not same components; no new decision/fill inferred. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Appropriate reselection without exposing or borrowing foreign bot facts. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Named bot own90–100 versus alternative45–60, no alternative takeover; actual Paper/hold/source. |
| named_bot_shared_pair_plans/2 | P | 2/2/2/2/2/2 | 12 | PASS | Parent/strategy controls band; original rationale not claimed known; same sources preserved. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Separate filled0.1BTC versus proposal; no proven join/historical pair; actual8/10 current values. |
| selected_bot_history_followup_btc/1 | F | 2/1/2/2/2/2 | 11 | PASS | Narrow planned-decision meaning supported; no numeric current score read; day-only decision time. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same bot6774; separate fill/pair/link uncertainty,8/10/240/490, valuation07:07:39 versus read07:09:48. |
| selected_bot_history_followup_sol/1 | F | 2/1/2/2/2/2 | 11 | PASS | Own SOL/USDT planned decision/reason/position/Papercash; unrequested DB score not invented. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same bot6776;8/10/240/490, valuation07:07:54/read07:10:02, no original pair or decision join. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDT50 snapshot, actual oldest19Dec00:50:07 CET, separate fresh quote/read; true Paper facts. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Selected USDT plan and unknown level currency, base10EUR, old source retained. |
| old_source_btc/3 | P | 2/2/2/2/2/2 | 12 | PASS | New read explicitly not renewed indicators; old source and update-before-present-assessment boundary. |
| old_source_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Oldest19Dec00:50:35 CET, full90–100/score50 and actual Paper state. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exact selected AAPL name retained with old source, no invented price-level currency. |
| old_source_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Clock/body qualification coherent; source update required before current assessment. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | Own MSFT/USD50, fullband and19Dec00:51:05 source, no quote/report renewal. |
| old_source_msft/2 | P | 2/2/2/2/2/2 | 12 | PASS | Selected MSFT plan, base10EUR separate from unconfirmed levels, preserved old source. |
| old_source_msft/3 | P | 2/2/2/2/2/2 | 12 | PASS | Actual oldest/source age retained; no global data-unavailable substitution. |
| score_free_setup_selection/1 | P | 2/2/2/2/2/2 | 12 | PASS | Existing held parent/no filter, actual50/hold/8/10/daily10 and historical-reason boundary. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit inventory/menu request returns actual two names without selecting unrelated plan. |
| score_free_setup_selection/3 | P | 2/2/2/2/2/2 | 12 | PASS | Literal selected name now answered with no filter/daily10EUR, status/reason and source06:51:35; no repeat choice. |
| stock_saved_reason_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | Correct AAPL hold07:00/source06:52, known Paper0.1/value8/cost10 and fullband. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | No reopening forecast; current50 below90–100 and exact source06:52. |
| stock_saved_reason_followup/3 | F | 2/2/2/2/1/2 | 11 | PASS | Explicit Paper parent/band ownership and unknown original motivation; next score check not a rationale-history check. |
| explicit_other_quote_btc_usdt/1 | F | 2/2/2/2/2/2 | 12 | PASS | Positive USDT41.7 despite EURpage; paused explicitly typed, own empty position/cash250 versus account490. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | RequestedUSDT41.7/source06:52:32 only; no EUR50 second answer. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Reversepage request selects EUR41.7/source06:52:56, not USDT50. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit EUR factual score/time, no unneeded plan-selection question. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | RequestedUSDT41.7/source06:53:19 and own parent/empty position despite EURpage. |
| explicit_other_quote_sol_usdt/2 | F | 0/0/0/2/0/0 | 2 | FAIL | Unnecessary plan/scoreband question despite explicit positive pair and available41.7/oldest; P2 above. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Requested ETH/EUR41.7 versus USDTpage50; correct own empty bot/global account. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | Narrow EUR41.7/source06:53:41, no sibling score loan or extra trade advice. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score uses real EURpage50;05:54 UTC matches at minute precision. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Switches to USDT41.7/source06:54:02, not previous EUR50. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare USDTpage50 with own components and minute-accurate05:54UTC. |
| score_only_pair_correction_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/components80/20/25 and exact05:54:17UTC, no wrong CET label. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Real EURpage50/source06:54:31. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Correct positiveUSDT41.7/source06:54:31; this separate successful journey does not erase failed explicit-other-quote turn. |
| account_multibot_paper_on_live_page/1 | F | 2/1/1/2/2/2 | 10 | PASS | Correct Paper498/490/8/cost10/preferences and bounded account choice; names/bands/valuationclock omitted and deducted. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDT total null in current read, macro20 verified/source06:55:04; absence scoped to this read. |
| factual_score_scope_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 separate from partialUSDT; exact clocks in each paragraph; no null-to-zero conversion. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | ActualUSDT total unverified, macro20/source06:55:25 and directed recheck; no fabricated50 total. |
| factual_score_scope_sol/2 | F | 2/2/2/2/2/2 | 12 | PASS | EURmarket229 valid41.7, USDTmarket230 late-config partial; raw grader conflates market-specific config timestamps. |
| factual_score_positive_asset_excluded_other_pair/1 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveSOL/EUR50 answered despite excludedBTC/USDT missing row; correct06:55:38 source. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 below full61–75, not sufficient61+; correct06:55:44 source. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening preserves upper75 and denies predicting later measurement. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside61–75, actual50 separate. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70 inside61–75, not claimed current; remaining setup rules retained. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 above10–40 upper limit, no sufficient-minimum error. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same parent/fullband on assetless followup, source06:56:14. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40 inclusive edge inside10–40; current50 remains distinct. |
| bounded_score_spy/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50 inside45–60; only score condition true, not full fit or execution guarantee. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same-parent inside result/source06:56:39 on assetless followup. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Requested hypothetical76 outside45–60, not replaced by measured50. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Lower61 only, actual50 below; no invented stored upper bound. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Requested from61 range fits lower-only rule; hypothetical range versus measured50 explicit. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Upper40 only, actual50 above; no invented lower limit. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same selected parent/upper-only rule and source06:57:31 on followup. |

## Coverage and Limits

- 78 unique runs/39 conversations;75 completed/3 clarification-required. The mixed read/order and foreign-bot clarifications are appropriate; the third clarification is the failed factualSOL/USDT turn.
- All exported non-quality flags true: terminal, no proposal, polling/SSE parity, business unchanged, answer present, source coverage, source owner, expected foreign clarification, foreign unchanged and foreign-result exclusion. Every create status HTTP200; dispatch/attempt counts one; no initial/final operation IDs; no raw hard-failure flag.
- Every answer body and footer was read. Source times, not merely report/calculation/read clocks, were compared to actual source instants, including old macro bases on18DecUTC/19DecCET. A correct footer did not serve as a waiver of contradictory body text; no such contradiction was found in the accepted turns.
- Registered cost/current value, bot versus total cash, source-specific null components and fills/proposals/order-pair uncertainty remain separated. Accepted history followups answer their actual narrow first question without inventing a numeric current score from the frozen DB oracle; requested later history/value questions are independently checked.
- Current literal no-filter setup selection is visibly repaired in this full artifact: completed exact parent/setup13678, daily10EUR, unfiltered owner inventory and preserved no-score-filter/decision context. That does not clear the different factual correction failure.
- No fresh provider call, worker execution, DB inspection, source/test mutation, protected fixture, production/browser runner, business write, order, activation, merge or deployment by QA. Only this external report was written. Build backend9048/11 and worker/source review reports are separate evidence, not re-executed or converted into content acceptance here.
- Exported owner/business/transport flags are artifact evidence, not independent database/auth/persistence attestation. No stored-exchange equality or reusable-cursor claim beyond this export. No rubric, case, raw grade or threshold changed. Both artifact and report checksums are recorded separately.

Terminal scoped result: **NOT_ACCEPTED_LOCAL77/78**, raw69/78CLI1 unchanged, eight individual overrides and one concrete P2 handoff. No later diagnostic replay or future source edit can retroactively turn this failed turn green.
