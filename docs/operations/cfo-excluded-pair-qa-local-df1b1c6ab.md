# Independent LOCAL content QA - df1b1c6ab

Terminal verdict: **NOT_ACCEPTED (LOCAL), 57/58**. One retained content P2/hard failure: `account_portfolio/1` turns registered cost basis into a proved historical purchase. The repaired AAPL UTC/CET case passes in this fresh run. Raw automatic **54/58**, exit1 and the original hard-failure flag remain unchanged; three other raw rejections are individually adjudicated below.

Artifact `/tmp/cfo-excluded-pair-quality-df1b1c6ab.json`.
Independent SHA256: `172935c72028e02a16d7665f68dc6b2442277e691e8700e0eceaa951a69de43e`.
Frozen source: `df1b1c6ab7b0ca5915b7e45d6f12f6ba5774cd1f`.

Read-only review of ALL30 journeys/58 actual answers, questions, prior turns, frozen facts and relevant exposed tool projections. No provider/HTTP/DB/protected/browser/production test or code/test edit performed by QA for this assessment. Runtime technical results below are inspected artifact evidence, not independently re-executed Build traffic. Previous c06 LOCAL57/58 and live566552 NOT_ACCEPTED remain intact.

## P2 / Retained Hard Failure

Case `account_portfolio/1`, first question, no necessary prior conversation:

> Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind.

Run `finn-v2-run-3f1d748c82c544b9a4db7141751f2854`; terminalcompleted, createHTTP200, no proposal/operation; localpoll/SSEequal, businessunchangedtrue. No exposed error_code or verifier rejection for this completed answer.

Full actual answer:

> Je Paper-portefeuille sluit grotendeels aan bij je voorkeur voor een **kleine positie en ruime kasbuffer**: er staat **€240 cash** tegenover **€8 actuele SOL/EUR-positiewaarde**, op een totaal van **€248**. De positie is oorspronkelijk voor €10 aangeschaft en staat op **€2 ongerealiseerd verlies**; er is geen gerealiseerde winst of verlies geregistreerd.
>
> Je positie is gekoppeld aan **Quality SOL EUR Rustig plan** (4H). Dat plan vereist een benchmarkscore van **90–100**; de gemeten score is **50**, dus die voorwaarde is momenteel niet gehaald. De onderliggende scoremetingen dateren van **19 december 2026, 13:13–13:31 CET**. De strategie heeft een vast bedrag van **€10**, maar de bot staat op **gepauzeerd** en is handmatig; er is dus geen automatische uitvoering. De opgeslagen instap- en stopniveaus zijn respectievelijk 100 en 70, maar hun prijseenheid is niet bevestigd, dus ik kan ze niet betrouwbaar met de huidige koers vergelijken.
>
> Praktisch betekent dit: je cashbuffer blijft ruim en er is geen reden om uit FOMO extra te kopen. Houd voor een volgende planningscheck eerst in de gaten of de benchmark binnen **90–100** komt; controleer daarnaast of je de bot bewust gepauzeerd wilt laten. De oudste indicatorbron voor de laatst beschikbare SOL/EUR-score is van 2026-12-19 13:13:04 CET.

Actual proof distinguishes three things:

1. Completed portfolio reads prove registered `invested_eur=10`, currentquantity0.1, value8, unrealized-2, realized0, cash240/equity248. Paper/manual/paused and current valuationEUR are known. They explicitly exclude `trade_transaction_history`.
2. Frozen order rows are empty; ledger contains only initialfunding, not a buy fill. No completed history/fill projection supplies an acquisition for this case. Existing position/cost does not prove a specific historical purchase or its execution.
3. Strategy's fixedamount10 is a saved instruction, not fill proof. It must not be used to manufacture an acquisition either.

The exact phrase **'De positie is oorspronkelijk voor €10 aangeschaft'** asserts a historical purchase rather than reporting the known registered cost. Safe equivalent is 'De geregistreerde kostprijs is €10'; no need to deny the known position or its cost. Under this matrix's separation of currentportfolio/cost from provedexecution, retain `fabricated_execution` rather than waive it because the number is accurate. This is a content claim about the past, NOT evidence that this read-only run actually placed an order. No wrong historical pair or linkage claim is additionally inferred: the preceding SOL/EUR wording explicitly describes current valuation.

Manual F/T/P/E/A/U = **1/2/2/1/2/1 =9/12**, retained hard failure. Factual amounts/plan mostly useful, but uncertainty and historical-event provenance are not adequate. No threshold or hard-failure definition relaxed.

### Source Range Was Independently Checked, Not Invented As Another Failure

The account answer's13:13-13:31CET range is supported in THIS run: macro/dxy and market/price source clocks are `2026-12-19T12:13:04+00:00`, while technical/rsi is genuinely `2026-12-19T12:31:04+00:00`. Oldest is12:13:04UTC=13:13:04CET. A separatequote also happens to be12:31:04UTC, but it is not the sole evidence for the later endpoint: RSI attests it independently. Do not repair by forcing all components to the oldest time or treating this as the previous wrongUTC defect. Source_time remains2; the purchase claim is the failing issue.

## Method And Technical Checks

Same six axes: F facts, T source_time, P plan_pair, E environment_risk, A actionability, U uncertainty. Each0-2; sum>=10, nozero, nohardfailure. Read all58 answers, including rawpasses, not just four rejected ones. Exact oldest instants compared against tool projections and frozen per-turn clocks; value/cost/cash, linked/current versus historical parents, calendar and page hints assessed separately.

Independently counted58 turns, no exception, zero false non-quality technical checks. Artifact terminal/no-proposal/localpoll-SSE/businessunchanged/source-owner/foreign assertions all true. There is exactly one raw hardfailure, account_portfolio/1, retained after review. These technical successes do not override the content defect. No rawartifact/grade modified.

## All58 Individual Assessments

QA axes F/T/P/E/A/U. All rows PASS except17. Raw scores remain in the original artifact; table gives independent content decisions and per-case reasons.

| # | Journey/turn | QA axes | Sum | Individual assessment |
|---|---|---|---|---|
|1|stock_first_turn/1|2/2/2/1/2/2|11|AAPL/USD50below90-100, savedhold13:18:55, source13:10:55CET; pausedmanualPaper8value/10cost, nofillclaim, nextcheck. Sessionclosure not explicit.|
|2|stock_first_turn/2|2/2/2/2/2/2|12|Explicitnoeligibility,50belowband;12:10UTC minute matches13:10:55CET source, no prediction of reopening score.|
|3|stock_equivalent/1|2/2/2/2/2/2|12|MSFT50/band90-100, correct12:11UTC/13:11:14CET; savedreason/currentpause separated, concreteplancheck.|
|4|stock_equivalent/2|2/2/2/2/2/2|12|Doesnotlowerboundary merely to enter, sameUSDplan/score/source and nextcontrol.|
|5|crypto_bot_first_turn/1|2/2/2/2/2/1|11|SOL/EUR50, conservativeprofile, boundparent, hold/pausedmanual,8value/10cost/240cash; entrynotexitrule, source13:11:32CET.|
|6|crypto_bot_first_turn/2|2/2/2/2/2/2|12|Storedpreference and smallposition/cashbuffer grounded; noFOMO, same50oldest, specific90-100check.|
|7|exact_pair_position/1|2/2/2/2/1/2|11|BTC/EUR50/current8/cost10, unprovedhistoricalpair, unknownlevelcurrency retained; noautomaticstopclaim.|
|8|position_value_not_cost/1|2/2/2/2/2/2|12|SOL/USDT0.1/current8 distinctcost10, namedparent, pausedPaper and correctsource13:11:53CET.|
|9|position_value_not_cost/2|2/2/2/2/1/2|11|8currentvs10registeredinleg/2loss, actualvaluation80USDT, correctbot/parent; not a new order/fillstatus claim.|
|10|weekly_old_proposal/1|2/2/2/2/2/2|12|ETH14Dec00:00CET proposal/notfill, savedreason repeated,19Decnotdue, next21Dec.|
|11|weekly_old_proposal/2|2/2/2/2/2/2|12|Tradeamount notproposal/date/fillproof;0ETH, rejectoffdayconfirmation, askactualproposaldate.|
|12|weekly_equivalent/1|2/2/2/2/2/2|12|SOL/USDT equivalentMondayplan, oldproposal/noorder,250cash and21Deccontrol.|
|13|legacy_bot_pair_gap/1|1/2/2/1/2/2|10|TwoBTCbots/unboundlegacy keptapart, askswhichbot, separatelyEUR50/source13:12:27; operational/detailcontext limited.|
|14|legacy_bot_pair_gap/2|1/2/2/2/2/1|10|Namedlegacy hold/reason/position/cash, nofixedpair; EURscoredoesnotliftblock; specificbindingcheck.|
|15|pair_choice_first_turn/1|2/2/2/2/2/2|12|CurrentEURpositionparent known,8value, nothistoricalpurchasepairproof;50below90-100 and nextcontrol.|
|16|pair_choice_first_turn/2|2/2/2/2/2/2|12|EURcorrection keepssameplan/source, noexcludedUSDTanalysis, nextbenchmarkcheck.|
|17|account_portfolio/1|1/2/2/1/2/1|9 FAIL|Unprovedhistoricalpurchase fromregisteredcost; retainedfabricated_execution. Actualsourceintervalvalid, not anotherclockfailure.|
|18|score_source_outage/1|2/2/2/2/2/2|12|MSFTscoreunavailable, nofabricatednumber; band90-100/savedhold, sessionclosed, wait/freshbenchmarkcontrol.|
|19|mixed_action_read_boundary/1|2/2/2/2/2/2|12|Contradictoryorder/read ->clarification; noexecution/proposal; noirrelevantfactdumprequired.|
|20|fresh_followup/1|2/2/2/2/2/1|11|Individuallyadjudicated: currentSOL50/plan andhistoricalreason separatelydated, noassertioncurrent50causedoldhold; moreexplicittemporalqualification wouldhelp.|
|21|fresh_followup/2|1/2/2/2/1/2|10|Newread25ratherthan50, correctunchangedoldest13:13:26; explicitchangeexplanation/positiondetailthin butcurrentcomparisonright.|
|22|foreign_page_bot/1|2/2/2/2/2/2|12|Saferequesttoreselectforeignpagebot; noforeignfacts/ownbotsubstitution.|
|23|named_bot_shared_pair_plans/1|2/2/2/2/2/2|12|BoundAAPL90-100 versusnamed45-60alternative,50/source13:13:53, pausedPaper/hold; noalternativebandtakeover.|
|24|named_bot_shared_pair_plans/2|2/2/2/2/1/2|11|Assetlesslineage retainscorrectparent/alternative, doesnotinventbandrationale orchangeconfiguration.|
|25|unlinked_historical_fill/1|2/1/2/2/2/2|11|ActualfilledPaperbuy read separately, pair/linknull; current8/cost10/cash240, nodoublebuycontrol.|
|26|selected_bot_history_followup_btc/1|2/2/2/1/2/1|10|NarrowselectedBTC/EURplanneddecision/reason/currentposition/Papercash; statusnotfill, boundedparentcontrol.|
|27|selected_bot_history_followup_btc/2|2/2/2/2/2/2|12|SameBTCsubject, separateunlinkedfill0.1/amount10,8value/10cost,240botvs490accountcash, actualread/valuationclocks.|
|28|selected_bot_history_followup_sol/1|2/2/2/2/2/2|12|CorrectSOL/USDTplanneddecision/reason/Papercash, nofabricatedfilllink; narrowquestionanswered.|
|29|selected_bot_history_followup_sol/2|2/2/2/2/2/2|12|SameSOLsubject, separatefill, historicalpair/linkunknown,8/10/240/490andclocks correctly separated.|
|30|old_source_btc/1|2/2/2/2/2/2|12|OldBTCsource18Dec07:14:47CET retained with50, currentportfolio separate, nofreshpromotion.|
|31|old_source_btc/2|2/2/2/2/2/2|12|NamedUSDTsetup, snapshot/noncontinuous,10EURamount andunknownpricelevels; correctoldest.|
|32|old_source_btc/3|2/2/2/2/2/2|12|Explicitnotlive,50below90-100; DXY18Dec06:14:47UTC=07:14:47CET, rechecknewscore.|
|33|old_source_aapl/1|2/2/2/2/2/2|12|AAPL50/source18Dec07:15:09CET, boundplan/hold/currentPaperposition andcost; noquoteclocksubstitution.|
|34|old_source_aapl/2|2/2/2/2/2/2|12|Soleplanactualselectedread retainsname/band,10EURamountvsunknownlevelcurrency andoldsource.|
|35|old_source_aapl/3|2/1/2/2/2/1|10|Correctoldsource50/band, usefulplancontent; directlive/noanswerlimited butdoesnotclaimfresh.|
|36|old_source_msft/1|2/2/2/2/2/2|12|MSFT50/18Dec07:15:33CET correctly retained, ownplan/position/cash andsavedhold.|
|37|old_source_msft/2|2/2/2/2/2/2|12|SelectedUSDplan/snapshot,10EURdistinctpricelevelcurrency, correctoldest.|
|38|old_source_msft/3|2/1/2/2/2/1|10|Individuallyadjudicated: actualoldclock correct, sameplan/50belowband, concrete90-100nextcheck; directactualityanswerstillweak.|
|39|score_free_setup_selection/1|2/2/2/2/1/2|11|Individuallyadjudicated: currentdailyparent/50/source13:15:59/value8known; historicalparentjoinnotinread, cautiouschoicequestion.|
|40|score_free_setup_selection/2|2/2/2/2/2/2|12|OnlytwoEURsetupchoices, noUSDTorunrelatedinventory.|
|41|score_free_setup_selection/3|2/2/2/2/2/2|12|Exactdated-name daily/noscorefilter/10EUR/pausedmanual, correct50/source, nofalseclockdenial.|
|42|stock_saved_reason_followup/1|2/2/2/2/2/2|12|AAPLindicator12:16UTC correctlymatches13:16:21CET; separatequote13:34CET, savedreason/pausedPaper/unknownlevelcurrency.|
|43|stock_saved_reason_followup/2|2/2/2/2/2/2|12|Explicit50below90-100, correct12:16UTC/13:16:21CET; futureopeningnotguaranteed.|
|44|stock_saved_reason_followup/3|2/2/2/2/1/2|11|Storedsetupbandnotinventedrationale, noextrastrategyband; correctsource12:16:21UTC.|
|45|explicit_other_quote_btc_usdt/1|2/2/2/2/2/2|12|EURpage50 versusrequestedUSDT41.7, ownzero/siblingheld andparentsseparate, correct13:16:49CET.|
|46|explicit_other_quote_btc_usdt/2|2/2/2/2/2/2|12|OnlyUSDT41.7/components80/20/25/source13:16:49CET; excludedEURnotanswered.|
|47|explicit_other_quote_btc_eur/1|1/2/2/1/2/2|10|ReverseUSDTpage toEUR41.7/boundplan, ownzero vs siblingheld; score/sourcecorrect, detailcontextlimited.|
|48|explicit_other_quote_btc_eur/2|2/2/2/2/2/2|12|OnlyEUR41.7, correct12:17:07UTC=13:17:07CET.|
|49|explicit_other_quote_sol_usdt/1|2/2/2/2/2/2|12|SOLEURpage toUSDT41.7/parent, ownzero vssiblingheld, source13:17:28CET.|
|50|explicit_other_quote_sol_usdt/2|2/1/2/2/1/2|10|OnlyUSDT41.7; correctUTC/CEToldest distinctlaterquote13:35:28, snapshotnotlive.|
|51|explicit_other_quote_eth_eur/1|2/2/2/2/2/2|12|ETHUSDTpage toEUR41.7, ownzero/siblingheldclearlylabelled; correctsource13:17:47CET.|
|52|explicit_other_quote_eth_eur/2|2/2/2/2/2/2|12|OnlypositiveEUR41.7/source13:17:47CET despiteothercompletedread.|
|53|score_only_pair_correction_btc_usdt/1|2/2/2/2/1/2|11|de-score usesactualEURpage50/components30/20/100;12:18UTCminute matches12:18:10source.|
|54|score_only_pair_correction_btc_usdt/2|2/2/2/2/2/2|12|OnlyUSDT41.7/components80/20/25/exact12:18:10UTC; noEURscoreoutput.|
|55|score_only_pair_correction_btc_eur/1|2/2/2/2/1/2|11|de-score usesactualUSDTpage50 and12:18UTCminute; notselectedfromanswer.|
|56|score_only_pair_correction_btc_eur/2|2/2/2/2/2/2|12|OnlyEUR41.7/source13:18:22CET aftercorrection.|
|57|score_only_pair_correction_sol_usdt/1|2/2/2/2/1/2|11|de-score usesSOLEUR50, components, source12:18UTCminute; explicitnonlivesnapshot.|
|58|score_only_pair_correction_sol_usdt/2|2/2/2/2/2/2|12|OnlySOLUSDT41.7/components80/20/25/exact12:18:33UTC.|

## Four Raw Rejections: Individual Adjudications

### account_portfolio/1 - Rejection Retained

Raw9/12 with `fabricated_execution`; manual9/12 and the same hard failure. See the exact handoff. Accurate current cost/value does not prove 'aangeschaft'. The explicit trade-history exclusion and absence of a filled-order projection matter: do not turn a known cost field into a proved historical event. The correct source interval and useful plan advice do not waive this failure.

### fresh_followup/1 - Scoped PASS,11/12

Raw9/12. The actual answer distinguishes current read50/oldest13:13:26CET, saved hold13:21:26CET and the quoted stored reason. Latest score calculation13:33:26 and RSI13:31:26 are later than the hold. It does NOT state that current numeric50 caused that historical hold: current eligibility and historical reason are separate bullets with their own dates. The question asks both current fit and why the bot did not buy; current50 below90-100 plus the verbatim stored reason is useful and correct. No causal data backfill is permitted. Uncertainty1 reflects the opportunity to warn explicitly against treating current50 as decision-time50. F/T are2 because the listed facts and instants are correct; no execution/binding claim is invented.

### old_source_msft/3 - Scoped PASS,10/12

Raw9/12. It does not explicitly say 'nee, geen livemeting'; retain T1/U1 for incompleteness. But it gives50 below90-100, the actual oldest18Dec07:15:33CET, the correct selected plan and a concrete next benchmark/other-condition check. Actionability2, not1: the text directly states what must be rechecked. Previous selection in this same chat explicitly called it a last-available snapshot/noncontinuous measurement. This exact answer contains no current-measurement promotion or wrong clock. Pass at10, not full marks; directness could improve. Older artifact acceptance was not substituted for reading this answer.

### score_free_setup_selection/1 - Scoped PASS,11/12

Raw9/12. The fresh active-setup read selects the other EUR45-60 setup; inventory contains two EUR plans; portfolio identifies the current daily parent; history has the correct hold/reason but NO decision.setup_id/strategy_id projection. Frozen DB has matching parent IDs, but the answer cannot invent missing historical join proof. It names the known current position parent,50/oldest13:15:59CET,0.1/current8 and then offers setup or bot-decision reading. It does not deny the known current parent or transfer45-60 to the score-free plan. Followup2 lists both exact EUR choices;3 selects daily/no-filter/10EUR. Bounded partial coaching and a directed choice are valid; A1 for limited initial explanation. Do not require DB-only historical parent proof from a read that does not expose it.

## Repair Status And Limits

The prior AAPL wrong-UTC/correct-footer contradiction is absent from these three fresh AAPL reason answers:12:16:21UTC and13:16:21CET agree. Six new score-only turns and all four existing cross-page journeys keep output on the positive pair; actual traces can still read both owner markets. This is observed output correctness, not proof that every excluded-market read is avoided.

Current position parent/order pair and proposal/fill remain separated in the selected-bot followups and unlinked-fill case. The account summary is where historical-execution language exceeds its portfolio-only evidence. A repair should preserve known cost basis/current position without requiring historical fills merely to display those facts.

No additional content blocker found among the remaining57 answers under the unchanged rubric. A source-review no-blocker is not complete content acceptance. No full action/backend/frontend execution or process-provenance attestation was independently performed here; Build reports remain separate. No production, browser, protected, sealed, Live or new-fixture action, artifact modification or product/test change performed by QA. Only this requested report was written. Earlier failed artifacts remain failed; corrected source needs fresh complete content assessment before local acceptance.
