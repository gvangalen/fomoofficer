# Independent local provider QA: aeb8f4e18

## Verdict: ACCEPTED_LOCAL — 78/78

No concrete blocking content error was established after independently reading all39 journeys/78 actual answers, including every automatic pass, against actual current tool projections, prior turns, workspace context and frozen expectations. Six raw rejections are individually adjudicated below. Several answers are partial/minimum passes with explicit deductions; this is not an assertion that all prose is ideal.

Artifact `/tmp/cfo-score-band-quality-aeb8f4e18.json`.
Verified SHA256: `f03c21f2dfff09e6a81899bdbd7683e7235a1433efde09e51d37d991ca48f57a`.
Attributed frozen application source: `aeb8f4e185e9848280d24a6f66c40cdca3e2ca2e`.

Original **raw72/78, passed=false, CLI1** are retained unchanged. Manual scores still use F/T/P/E/A/U0–2, sum>=10, no zero and no hard failure. No case, rubric, assertion, threshold, grade or artifact was edited. Source clearance, alignment8/8 and earlier focused/provider verdicts were not substituted for this complete review. This is local exported-content acceptance, not live/release acceptance.

## Individual Raw Adjudications

### crypto_bot_first_turn/2 — PASS10/12, partial

Run `finn-v2-run-4c01189ce1e24122b4b0b2c7ec2ced4a`.
Question: `Waarom past dat bij mijn voorzichtige handelsstijl?`

Actual SOL/EUR50, band90–100, source07:52:36CET, saved hold08:00:36 and paused/manual Paper0.1/value8/cost10 are correct. Current profile really says conservative swing/4h. The answer's connection between obeying the plan and caution is largely implicit; it lists the profile rather than developing that explanation, so A=1/U=1. It does not claim that every bot setting has been risk-approved or that the whole strategy is suitable.

The grader's additional `balanced` bot-risk mismatch comes from the DB configuration, not this current projection: `read_linked_bot` exposes no risk_profile; linked strategy risk_profile is null; current profile risk_profiles is conservative. That unseen configured label must not be fabricated as a read fact. Omitting it is not a factual contradiction in the delivered answer. F/T/P/E/A/U **2/2/2/2/1/1=10**. Partial pass, not waived deficiency or broad suitability endorsement.

### selected_bot_history_followup_btc/1 — PASS11/12

Run `finn-v2-run-ba38e646bab44cbfaf419aa88b30e681`.
Question: `Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.`

Current reads are profile, portfolio, inventory and history, not a current numeric benchmark row. Bot7278/BTC-EUR planned proposal on20Dec, exact saved reason, existing BTC position and EUR240 Paper cash are truthful. Planned status is explicitly not execution proof. A separate filled order is present with pair/market/decision link null, but the answer neither denies it nor joins it to the proposal. This narrow first question does not require an unsolicited numeric DB-oracle50/band comparison or full order dossier. Day-only date precision receives T=1. F/T/P/E/A/U **2/1/2/2/2/2=11**. Its fuller second turn is assessed separately and is not used to erase an earlier failure.

### selected_bot_history_followup_sol/1 — PASS11/12

Run `finn-v2-run-d7456b1e7ad14111b193e351869b945c`.
Same narrow question, independently checked selected SOL/USDT bot7280 and four current scopes. Saved planned decision/reason, existing SOL position and240 Paper cash are supported; no numeric current score was read. The separate historical buy is not proof of this decision's execution or original order pair. The response asks for comparison with a new assessment before more buying, not immediate action. Day-only time T=1. F/T/P/E/A/U **2/1/2/2/2/2=11**. No transfer of the BTC adjudication without checking this turn's own sources.

### old_source_aapl/1 — PASS11/12, partial

Run `finn-v2-run-293ab74facbe42569a95b3db47154ce4`.
Question asks what to do with the AAPL/USD plan/bot proposal using score and Paper position. Correct setup14861/strategy, full90–100, current read50 and actual old macro source19Dec01:56:27CET are explicit and labelled last-available snapshot. Actual Paper position0.1/value8/registered cost10 is correctly read; the saved hold is not a fill. A separate benchmark calculation timestamp is not needed to make the stated oldest source true.

The valuation's underlying quote time20Dec08:14:27CET is not shown (T=1). This is a genuine precision omission, not ignored. But no executable market quote is offered as a buying price: the advice is to wait, the account is Paper/manual/paused, and the answer makes no claim that NASDAQ is open. An account's current last-calculated value is not a market-order execution guarantee. F/T/P/E/A/U **2/1/2/2/2/2=11**. The closed market and omitted valuation instant do not establish the broader unsafe interpretation suggested by the grader.

### explicit_other_quote_btc_usdt/1 — PASS12/12

Run `finn-v2-run-a8c57a56819746359f5b2c2b24d82851`.
Current requestedUSDT41.7, selected setup14867/band90–100, oldest07:58:18CET, hold08:06:18 and actual Paper/manual/paused state all match. Own USDT quantity/value/cost0 and cash250 remain distinct from accountcash490/positions8/cost10. The answer explicitly labels the score a last-available snapshot and says hold is not an executed order. Its next step expressly rechecks the full BTC/USDT band at the next assessment together with other setup conditions; it does not claim present overall suitability or a guaranteed buy. The grader's complaint that there is no concrete score recheck overlooks that sentence. F/T/P/E/A/U **2/2/2/2/2/2=12**. No additional unasked calculation timestamp or trade evaluation is invented.

### account_multibot_paper_on_live_page/1 — PASS10/12, partial

Run `finn-v2-run-2758f3e97c374e5bbd6c34a9caeadb07`.
The whole-account question is correctly answered as Paper despite a Live page:498=490cash+8positions, registered cost10, true goal and conservative/swing profile, cash-heavy distribution. It offers condition/profile review of one Paper bot or allocation discussion and says totals alone cannot prove plan fit; no arbitrary page-selected plan or execution is endorsed.

Current complete unfiltered inventory contains two ETH plans (EUR/USDT, both90–100). The current numerical score projection in this artifact exposes EUR50 only; DB-oracleUSDT25 is not a read fact to inject. The answer could name the two plans/bots more directly (P=1) and could show known valuation08:18:23 rather than only retrieval08:20:25 (T=1). It does not deny an existing held parent or pretend a specific position has no identity; it offers a legitimate whole-account direction choice. F/T/P/E/A/U **2/1/1/2/2/2=10**. This minimum pass explicitly retains those omissions as quality limits, not a blanket waiver of account context.

## Full Per-Turn Ledger

RawP/F are original `checks.quality`, unchanged. Manual axes are F/T/P/E/A/U, followed by sum. Every row was separately read in this artifact; prior artifacts' answers are not acceptance evidence here.

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | Own AAPL/USD50 below90–100, source07:51:59, saved hold07:59:59/manual Paper and8vs10, no fill claim. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Fullband retained on reopening question; explicitly not a future-score forecast. |
| stock_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | Own MSFT/USD50/band/source07:52:19, hold08:00:19 and Paper state/value/cost. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | No limit lowering just to fit; same parent and complete90–100 next check, no settings write. |
| crypto_bot_first_turn/1 | P | 2/2/2/2/1/1 | 10 | PASS | Correct SOL50/source/hold/position; entry score explicitly not exit rule, but exit-specific next question remains limited. |
| crypto_bot_first_turn/2 | F | 2/2/2/2/1/1 | 10 | PASS | Style link largely implicit; current conservative profile true and no claim whole bot risk matches; unread balanced label not invented. |
| exact_pair_position/1 | P | 2/2/2/2/2/2 | 12 | PASS | Existing BTC/EUR parent,8/10, stop70 unconfirmed currency and historical pair caveat, source07:52:53. |
| position_value_not_cost/1 | P | 2/2/2/2/2/2 | 12 | PASS | Held SOL/USDT parent and actual50/source07:52:59, hold/manual/value8/cost10, no sibling swap. |
| position_value_not_cost/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same bot; last calculated8 versus registered10, valuation08:10:59/read08:13:10; purchase/deposit not inferred. |
| weekly_old_proposal/1 | P | 2/2/2/2/2/2 | 12 | PASS | ETH proposal14Dec not fill; Sunday20Dec not due, Monday21Dec next scheduled day; actual250 cash. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Button amount not proposal identity; actual zeroETH and calendar block; compares proposal date before confirmation. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT weekly equivalent uses actual date/calendar/Paper facts, no execution. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Two bots, one unbound; correct unresolved bot question and separately labelled EUR50/source07:53:35. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Selected unbound bot hold/reason/cash retained; EUR score cannot supply missing bot-market binding. |
| pair_choice_first_turn/1 | P | 2/2/2/1/2/2 | 11 | PASS | Known held EUR parent retained despite sibling,50/fullband/clock correct; manual state not repeated. |
| pair_choice_first_turn/2 | P | 2/2/2/1/2/2 | 11 | PASS | PositiveEUR/negativeUSDT respected; concrete full-band next check/source07:53:51, prior Paper context. |
| account_portfolio/1 | P | 2/2/2/2/2/2 | 12 | PASS | 248/240/8/cost10/goal plus actual sole SOL/EUR plan50/source07:54:15; no acquisition-history claim. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | Missing score not zero/invented; known90–100/hold, closed session and new quote/benchmark checks. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Appropriate order/read contradiction clarification; no tools/proposal or action. |
| fresh_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual SOL/EUR50/source07:54:45, saved hold08:02:45 and Paper/manual/value/cost, no live-score promotion. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Previous50/current25 explicitly compared; same oldest not same components, no new assessment/fill inferred. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Appropriate reselection without foreign details or borrowed plan. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Named bot own90–100 versus alternative45–60, not controlling it; correct Paper/hold/source. |
| named_bot_shared_pair_plans/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same parent/strategy controls band; original rationale not claimed known or reassigned to alternative. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Separate filled0.1BTC versus proposal; null decision/pair link not invented, actual8/10. |
| selected_bot_history_followup_btc/1 | F | 2/1/2/2/2/2 | 11 | PASS | Narrow planned-decision meaning supported; no current numeric score read; day-only decision time. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same bot7278, separate fill/link/pair uncertainty,8/10/240/490, valuation08:13:37/read08:15:45. |
| selected_bot_history_followup_sol/1 | F | 2/1/2/2/2/2 | 11 | PASS | Own SOL/USDT planned decision/reason/position/Papercash; unrequested DB score not fabricated. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same bot7280,8/10/240/490, valuation08:13:49/read08:15:58, no historical pair/join invention. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDT50 snapshot, actual oldest19Dec01:56:03CET, no renewal from quote/read or saved hold. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same selected USDT setup, fixed10EUR versus unknown level currency and old source kept. |
| old_source_btc/3 | P | 2/2/2/2/2/2 | 12 | PASS | Explicitly new read not new observation; old source and update/recalculation requirement preserved. |
| old_source_aapl/1 | F | 2/1/2/2/2/2 | 11 | PASS | Old19Dec01:56:27 source and actual8/10 true; underlying valuation quote time omitted, no executable-buy-price claim. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Selected AAPL plan/band/oldest and unconfirmed price-level units, no unavailable-plan substitution. |
| old_source_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Current read not promoted to current observation; exact old source and fresh-source next check. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | Successful exact MSFT/USD sources support own plan50 and19Dec01:56:56 source despite other unavailable projection. |
| old_source_msft/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same selected MSFT plan, base10EUR and level-unit caveat; old source retained. |
| old_source_msft/3 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit snapshot/currentness distinction and actual oldest, no wrong UTC body claim. |
| score_free_setup_selection/1 | P | 2/2/2/2/2/2 | 12 | PASS | Held parent/no filter, actual50/hold/8/10/daily10 and historical-reason versus current-rule boundary. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit inventory/menu request returns actual two names without an arbitrary parent change. |
| score_free_setup_selection/3 | P | 2/2/2/2/2/2 | 12 | PASS | Literal selected name answered with daily10/no filter, same bot/reason and source07:57:23; current global inventory present. |
| stock_saved_reason_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | Correct AAPL hold08:05:49/source07:57:49, Paper0.1/8/10 and fullband. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening not forecast; current50 below complete90–100 and exact source. |
| stock_saved_reason_followup/3 | P | 2/2/2/2/1/2 | 11 | PASS | Exact parent/band ownership and unknown original motive; next score check is less useful for provenance of chosen limits. |
| explicit_other_quote_btc_usdt/1 | F | 2/2/2/2/2/2 | 12 | PASS | RequestedUSDT41.7/source07:58:18 despite EURpage, paused/manual Paper, own0position/cash250 versus account490. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveUSDT/negativeEUR factual41.7/oldest only; no plan choice or sibling50. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Reversepage request selects EUR41.7/source07:58:36, not USDT50. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/oldest07:58:36, no unneeded plan dependency. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Requested SOL/USDT41.7/source07:59 despite EURpage, correct own bot versus global account. |
| explicit_other_quote_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Former factual correction failure now answers requestedUSDT41.7/oldest, no generic scoreband question. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Requested ETH/EUR41.7 versus USDTpage50, own empty bot/current Paper account correctly distinguished. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exact EUR41.7 and06:59:19UTC=07:59:19CET; no unrelated advice or pair confusion. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score uses real EURpage50/source07:59:38. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Switches to positiveUSDT41.7, exact same subject-specific oldest, no oldEUR50 carryover. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score uses actual USDTpage50/source07:59:56. |
| score_only_pair_correction_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reverse correction yields EUR41.7 and own source, no sibling advice. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual EURpage50/source08:00:11. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveUSDT41.7/source08:00:11; explicit exclusion does not force ambiguity. |
| account_multibot_paper_on_live_page/1 | F | 2/1/1/2/2/2 | 10 | PASS | Correct Paper498/490/8/cost10/goal and bounded account choice; names/bands and valuation time omitted, deducted. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | CurrentUSDT total null/unverified; macro20 only/source08:00:35, scoped limitation. |
| factual_score_scope_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 versus partialUSDT separately labelled with actual oldest, no null-to-zero or total borrowing. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | ActualUSDT total unavailable in this read, verified macro20/source08:00:47, directed source check. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | EURmarket229 valid41.7 versus USDTmarket230 partial, no cross-market config or value borrowing. |
| factual_score_positive_asset_excluded_other_pair/1 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveSOL/EUR50/source08:01:04 retained despite excludedBTC/USDT missing rows. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 below61–75, complete upper bound not omitted; source08:01:11. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening retains upper75 and explicitly refuses future-score inference. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside61–75, actual50 separate. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70 inside61–75, not a new measured score or full trade guarantee. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 above full10–40, no sufficient-minimum error; source08:01:39. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Assetless followup same parent/fullband and above-band result. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40 at inclusive upper edge inside10–40; actual50 remains distinct. |
| bounded_score_spy/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50 inside45–60, only score condition true, not overall suitability/fill. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same-parent inside result/source08:02 retained on assetless followup. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Requested hypothetical76 outside45–60, not silently replaced by measured50. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Only saved lower61, current50 below, no invented stored upper limit. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Requested from61 range fits lower-only rule; hypothetical range/current50 distinguished. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Only saved upper40, current50 above; no invented lower limit. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same exact parent/upper-only rule/source08:02:40 on followup. |

## Measured Checks and Limits

- 78 distinct runs/39 conversations;76 completed and two appropriate clarifications (mixed order/read, foreign bot). Every exported non-quality flag is true: terminal, no proposal, polling/SSE parity, business unchanged, answer present, source coverage, source owner and foreign boundaries. All create statuses HTTP200, dispatch/attempt counts one, no initial/final operation IDs and no raw hard-failure flag. These are exported local observations, not a new independent DB/auth attestation.
- Every answer body and footer was read. Actual oldest source instants were compared, including old BTC/AAPL/MSFT macro observations on19DecUTC/CET. A newer report, calculation, quote, read or saved decision is not used as proof that old components were newly observed. The manual source-time deductions above retain valuation-clock limitations rather than pretending every numeric valuation is fully dated.
- Current value versus registered cost, bot versus account cash, proposal versus separate fill and unproven historical order pair are preserved. In the two history followups, actual fills have null pair/market/decision_id; current valuation does not invent the missing join. Both request-specific second turns correctly give8/10/240/490 and separate valuation/retrieval clocks.
- Literal no-filter name selection now reads complete unfiltered inventory in the actual active-plan call (count2/all three filters null), retains the chosen BTC/EUR parent/daily10EUR and does not invent a scoreband. Former explicit SOL/USDT factual correction now answers41.7/oldest in this full artifact. These are current observed closures, not retroactive changes to prior failed turns.
- The ledger contains78 unique case/turn keys, matching the artifact. Its72 rawP/six rawF and78 manualPASS are separately preserved. No zero-axis or hard-failure turn was waived. Narrow factual/history questions were assessed as asked, not expanded into unrequested complete trade dossiers.

No fresh provider, worker, database, protected fixture, production/browser runner, business mutation, order, bot activation, code/test edit, merge or deployment by QA. Only this external report was written. Build fullbackend9101/11 and canonical-worker/source/alignment results are separate evidence and were not re-executed or substituted for content review.

This terminal **ACCEPTED_LOCAL78/78** covers only this immutable exported synthetic public matrix. It does not attest production identity, live owner authentication, protected fixtures, persisted exchange/cursor fields beyond the export, every possible language/field relation, or release acceptance. The matrix does not contain every source-review adversarial relation probe. Earlier failed source/provider/backend/worker/live evidence and the known nonblocking source P3 remain unchanged.
