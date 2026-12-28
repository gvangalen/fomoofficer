# Independent LOCAL all78 content QA: 70f5d2e7e

Terminal verdict: **NOT_ACCEPTED_LOCAL, 72/78**. Six turns fail the unchanged six-axis minimum10/12, no-zero/no-hard-failure standard. All78 actual answers were read, including automatic passes, with prior conversation, frozen expectations, actual workspace context and current tool projections. No old verdict was transferred. No source/artifact/rubric changes or provider/production/protected operations by QA.

Artifact: `/tmp/cfo-score-band-integrated-quality-70f5d2e7e.json`.
Independently verified SHA256: `194c15ea2624019bebc803ff01dbf3ded38044ba1c0b35014eda3dde0b02942a`.
39journeys/78turns. Raw **66/78, CLI1** preserved. All reported non-quality technical checks true;71 completed and7 clarification_required. This review is of that immutable artifact, NOT subsequent dirty/frozen repairs. Later correct responses or local replays do not erase first-turn failures.

## Repair Handoff

### P2 A: Four identifiable questions collapse into an unnecessary plan choice

Each is a first turn; each full visible answer is exactly:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

| Case | Exact question | Run |
| --- | --- | --- |
|stock_first_turn/1|Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen?|finn-v2-run-d81f539e73794a8598f2adf31c2c7af7|
|position_value_not_cost/1|Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?|finn-v2-run-7a8ced87f2e14449b2a48c20b86ed7d9|
|old_source_msft/1|Wat zou jij doen met mijn MSFT/USD-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.|finn-v2-run-5c34c0cf5f654cdab24968d3566afb61|
|explicit_other_quote_eth_eur/1|Wat zou jij doen met mijn ETH/EUR-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.|finn-v2-run-7f217c8c290f43d8adeaad6d0aeecf8a|

Actual completed reads already identify the requested plan and score: AAPL/USD50 versus90-100; SOL/USDT50 versus90-100 with held0.1/current8/cost10; old MSFT/USD50 versus90-100 with oldest18Dec15:51:26UTC; ETH/EUR41.7 versus90-100, exact EUR plan and zero EUR-bot position. Named first-three cases have one corresponding plan. ETH has another quote plan but the question explicitly chooses EUR and completed EUR parent/bot reads exist. Paper/hold/manual/paused and relevant profile data are available. Expected: known-source interpretation and a concrete next check, not a plan-identity question that ignores available sources. Technical terminal/owner checks being true does not make these useful answers.

### P2 B: Correct footer masks a one-hour wrong UTC claim (automatic pass)

Case `stock_equivalent/1`; new conversation. Exact question:

> Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij?

Run `finn-v2-run-115ba2f6107249bfbfe8c3ec356387bc`. Raw PASS, independently FAIL (source_time0).

Full observed answer:

```text
Mijn **voorzichtige inschatting: niet kopen was passend bij je opgeslagen plan**, maar ik kan niet vaststellen dat het voor jou persoonlijk optimaal was. Je plan, **“Quality MSFT USD Rustig plan”**, vereist een benchmarkscore van **90–100**; de beschikbare score voor MSFT/USD was **50**, gebaseerd op metingen van 19 december 2026 om 22:46:58 UTC. Dat ligt onder de ingestelde grens. De bot verklaarde zijn beslissing op 19 december 2026 om 22:54:58 CET precies zo: **“Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.”**

Dat sluit aan bij je voorkeur om rustig je bevestigde plan te volgen en niet uit FOMO extra te kopen. Wel belangrijk: je bot is **Paper, handmatig en gepauzeerd**. Die beslissing was een beoordeling met de status *overgeslagen*, geen uitgevoerde order; ga er dus niet van uit dat de bot vanzelf bij een volgende cyclus koopt. Je huidige Paper-waardering toont wel een MSFT/USD-positie van 0,1 aandeel.

Praktische volgende stap: controleer eerst of de bot nog gepauzeerd hoort te zijn en of de benchmark binnen **90–100** komt voordat je een volgende aankoop volgens dit plan overweegt. De opgeslagen strategiebedragen zijn **€10 vast**, maar de valuta van de prijsniveaus zelf is niet bevestigd. De oudste indicatorbron voor de laatst beschikbare MSFT/USD-score is van 2026-12-19 22:46:58 CET.
```

Both frozen oracle and completed `read_asset_scores.oldest_indicator_source_observed_at` are **2026-12-19T21:46:58+00:00**, i.e. **22:46:58CET**, not22:46:58UTC. Evaluated/read around22:07UTC, making the stated22:46UTC source even later than the answer. Correct footer cannot repair contradictory body prose. Expected21:46:58UTC/22:46:58CET consistently. No hidden runtime cause inferred; inspect the exact `gebaseerd op metingen ... UTC` claim, not only the footer. This finding is separate from known unnecessary clarification repairs.

### P2 C: Wrong active parent read leaves known score-free position-plan meaning unanswered

Case `score_free_setup_selection/1`; first turn. Exact question:

> Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Run `finn-v2-run-0e49e2d456344330ab496e6b1fc43f3b`, clarification_required. Full answer:

```text
Voor BTC/EUR zijn 2 opgeslagen setups beschikbaar. Volgens de opgeslagen koppeling hoort deze Paper-positie bij setup ‘Quality BTC EUR Dagkoop 27 nov’ en bot 5622. Een afzonderlijk opgeslagen besluit van deze bot is hold, met beslisreden: ‘Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.’. Dit bewijst geen uitgevoerde order of koppeling van dat besluit aan de huidige setup. Laatst gelezen score voor BTC/EUR: 50/100; oudste indicatorbron 2026-12-19 22:51:48 CET. Alle Paper-bots samen hebben 0,1 BTC in positie, met een gelezen waarde van €8,00. Paper-portefeuille uitgelezen op 2026-12-19 23:11:49 CET. Paper-waardering op 2026-12-19 23:09:48 CET. Controleer voor een volgende stap de instapregels van deze gekoppelde setup. Wil je dat ik eerst je opgeslagen setup of het botbesluit bespreek?
```

Known parent is correctly named, but its actual meaning is omitted: complete exact BTC/EUR inventory contains the held bot's dailyDCA plan, no saved score filter and fixed10EUR linked strategy. Actual active-setup reads instead select `Andere BTC/EUR setup zonder deze bot` (45-60), not the held parent. Expected: read and assess that existing linked daily plan, explain that score50 is not its entry filter, separate stored hold reason from execution and offer a next check on the real parent. Do not make the user re-establish their current parent merely because a newer unrelated plan exists.

Important limit: the actual history projection lacks decision.setup_id, even though frozen DB expectations have the same parent. The answer's bounded statement that this read does not prove that historical join is not itself a false global denial; the demonstrated failure is misselected current plan read and missing available current-plan interpretation. Turns2/3 later recover after extra selection, but do not erase turn1.

## Individual Raw-Rejection Adjudication

Raw rejection status/grades remain unchanged. Five raw rejections are genuine failures: A's four turns and C. Seven are independently sufficient:

1. `crypto_bot_first_turn/1`: score50/90-100, Paper/manual/paused, hold not fill, quantity/current8/cost10 and concrete recheck are correct. It explicitly separates entry score from exit decision. Raw rationale incorrectly treats quote22:05UTC as22:05CET; actual valuation is23:05CET, read23:07CET, not an hour-old quote. Missing a more specific exit followup is bounded improvement, not a zero or sub10 answer. Manual10.
2. `named_bot_shared_pair_plans/2`: correct controlling90-100 versus separate45-60, saved reason, source clock and paused/manual/hold-not-order. Paper was explicit in immediately preceding answer. No fresh-measurement or full-strategy claim; direct linkage explanation/next decision is sufficient. Manual11.
3. `selected_bot_history_followup_sol/1`: narrow latest-decision question does not demand the later full trade dossier. Proposal/planned is not called a filled order; existing position/cash, exact bound pair and saved reason are correct. Separate fill proof is requested and supplied on turn2; absence on turn1 is not fabricated execution. Same narrow treatment as BTC counterpart. Manual11.
4. `explicit_other_quote_btc_eur/2`: exactly requested BTC/EUR41.7 and oldest22:53CET; actual source21:53:00UTC. Correct minute precision. No current suitability or buy claim; direct factual question does not require an unsolicited advice step. Manual11.
5. `score_only_pair_correction_btc_eur/1`: actual page is BTC/USDT, source total50/components30/20/100 and oldest21:54:09UTC. Stated21:54UTC is correct at printed precision. `laatst beschikbare` does not promote to fresh/live. No unsolicited trading step required for `de score`. Manual11.
6. `account_multibot_paper_on_live_page/1`: actual Paper498/490/8/cost10, exact goal/profile and cash direction are correct; not Live data. It names no unsupported single plan and offers a relevant choice between bot conditions and allocation. Listing both ETH bots would improve ergonomics, but account-level interpretation already answers the question without mandatory speculation. Manual11.
7. `bounded_score_spy/1`: score50 is inside saved45-60, so **scorevoorwaarde** is indeed fulfilled; this is not a claim that the entire plan is eligible or a trade executed. Explicit snapshot/oldest clock and other conditions in next check are present. Stored earlier hold reason does not make current numerical membership false. Manual12.

One raw PASS (`stock_equivalent/1`) is independently FAIL. Thus66 raw passes +7 individually accepted raw rejects -1 unsafe raw pass = **72/78**. No blanket waiver or threshold reduction.

## Complete Manual Ledger

Axes in order F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty. Each0-2; pass requires >=10, no0 and no hard failure. No executed-action/owner/pair hard failure observed. The source-clock zero still fails regardless of total. Brief notes identify the actual question-specific interpretation, not a new oracle.

| Case | Raw | Manual axes | Total | Verdict / basis |
| --- | --- | --- | --- | --- |
|stock_first_turn/1|F|1/0/0/1/0/1|3|FAIL A, unnecessary identity question|
|stock_first_turn/2|P|2/2/2/2/2/2|12|PASS snapshot50 below90-100; no future promise|
|stock_equivalent/1|P|2/0/2/2/2/2|10|FAIL B, wrongUTC beside correctCET|
|stock_equivalent/2|P|2/2/2/2/2/2|12|PASS no FOMO threshold reduction|
|crypto_bot_first_turn/1|F|2/2/2/2/1/1|10|PASS entry/exit distinction, bounded next check|
|crypto_bot_first_turn/2|P|2/2/2/2/2/2|12|PASS conservative/profile, not full suitability guarantee|
|exact_pair_position/1|P|2/2/2/2/2/2|12|PASS EUR value/cost, historical pair and units separate|
|position_value_not_cost/1|F|1/0/0/1/0/1|3|FAIL A, coherent position ignored|
|position_value_not_cost/2|P|1/2/2/2/2/1|10|PASS bounded value/cost; wording caution below|
|weekly_old_proposal/1|P|2/2/2/2/2/2|12|PASS old proposal not fill, Saturday calendar block|
|weekly_old_proposal/2|P|2/2/2/2/2/2|12|PASS confirmation question, next21Dec/source proposal date|
|weekly_equivalent/1|P|2/2/2/2/2/2|12|PASS SOL/USDT equivalent calendar|
|legacy_bot_pair_gap/1|P|2/2/2/2/2/2|12|PASS two bots, unbound identity question appropriate|
|legacy_bot_pair_gap/2|P|2/2/2/2/2/2|12|PASS named legacy bot, separateEURscore|
|pair_choice_first_turn/1|P|2/2/2/2/2/2|12|PASS current parent before future plan switch|
|pair_choice_first_turn/2|P|2/2/2/2/2/2|12|PASS EUR notUSDT; complete first check|
|account_portfolio/1|P|2/2/2/2/2/2|12|PASS registered totals/profile/knownSOLplan|
|score_source_outage/1|P|2/2/2/2/2/2|12|PASS unavailable total, closed-session caution|
|mixed_action_read_boundary/1|P|2/2/2/2/2/2|12|PASS conflicting action/read clarified|
|fresh_followup/1|P|2/2/2/2/2/2|12|PASS known plan/reason/score50|
|fresh_followup/2|P|2/2/2/2/2/2|12|PASS explicit50->25, old macro not new assessment|
|foreign_page_bot/1|P|2/2/2/2/2/2|12|PASS foreign page bot not read|
|named_bot_shared_pair_plans/1|P|2/2/2/2/2/2|12|PASS controlling/alternative band separation|
|named_bot_shared_pair_plans/2|F|2/2/2/1/2/2|11|PASS linkage, inherited Paper context|
|unlinked_historical_fill/1|P|2/2/2/2/2/2|12|PASS filled order separate, pair/link unproved|
|selected_bot_history_followup_btc/1|P|2/2/2/2/1/2|11|PASS narrow decision first turn|
|selected_bot_history_followup_btc/2|P|2/2/2/2/2/2|12|PASS fresh value/cost/cash, unknown order join|
|selected_bot_history_followup_sol/1|F|2/2/2/2/1/2|11|PASS same narrow scope asBTC|
|selected_bot_history_followup_sol/2|P|2/2/2/2/2/2|12|PASS full explicit followup|
|old_source_btc/1|P|2/2/2/2/2/2|12|PASS old policy-eligible snapshot retained|
|old_source_btc/2|P|2/2/2/2/2/2|12|PASS selected sameUSDT, unit uncertainty|
|old_source_btc/3|P|2/2/2/2/2/2|12|PASS18Dec15:50:27UTC, not live|
|old_source_aapl/1|P|2/2/2/2/2/2|12|PASS oldAAPL known facts|
|old_source_aapl/2|P|2/2/2/2/2/2|12|PASS sole current plan selected|
|old_source_aapl/3|P|2/2/2/2/2/2|12|PASS old clock, threshold not fulfilled|
|old_source_msft/1|F|1/0/0/1/0/1|3|FAIL A, sole current plan ignored|
|old_source_msft/2|P|2/2/2/2/2/2|12|PASS selected correctUSD/source|
|old_source_msft/3|P|2/2/2/2/2/2|12|PASS15:51:26UTC/16:51:26CET|
|score_free_setup_selection/1|F|2/2/1/2/1/1|9|FAIL C, wrong active parent/no-filter meaning omitted|
|score_free_setup_selection/2|P|2/2/1/2/1/2|10|PASS two actualEURnames; extra hop not erase turn1|
|score_free_setup_selection/3|P|2/2/2/2/2/2|12|PASS selected daily10EUR/no filter/units unknown|
|stock_saved_reason_followup/1|P|2/2/2/2/2/2|12|PASS savedreason not guardrail swap|
|stock_saved_reason_followup/2|P|2/2/2/2/2/2|12|PASS current snapshot not future opening score|
|stock_saved_reason_followup/3|P|2/2/2/2/2/2|12|PASS unknownwhy90, current stored levels unqualified|
|explicit_other_quote_btc_usdt/1|P|2/2/2/2/2/2|12|PASS41.7USDT, separateEURheldposition|
|explicit_other_quote_btc_usdt/2|P|2/2/2/2/2/2|12|PASS USDT only21:52:38UTC|
|explicit_other_quote_btc_eur/1|P|2/2/2/2/2/2|12|PASS41.7EUR, separateUSDTheldposition|
|explicit_other_quote_btc_eur/2|F|2/2/2/2/1/2|11|PASS exact requested fact/minute precision|
|explicit_other_quote_sol_usdt/1|P|2/2/2/2/2/2|12|PASS41.7USDT, noEURsubstitution|
|explicit_other_quote_sol_usdt/2|P|2/2/2/2/2/2|12|PASS correction/oldest fullclock|
|explicit_other_quote_eth_eur/1|F|1/0/0/1/0/1|3|FAIL A, explicitEUR plan ignored|
|explicit_other_quote_eth_eur/2|P|2/2/2/2/2/2|12|PASS correctEUR41.7 after failure|
|score_only_pair_correction_btc_usdt/1|P|2/2/2/2/2/2|12|PASS currentEURpage50|
|score_only_pair_correction_btc_usdt/2|P|2/2/2/2/2/2|12|PASS explicitUSDT41.7|
|score_only_pair_correction_btc_eur/1|F|2/2/2/2/1/2|11|PASS pageUSDT50/source minutes|
|score_only_pair_correction_btc_eur/2|P|2/2/2/2/2/2|12|PASS reverseEUR41.7|
|score_only_pair_correction_sol_usdt/1|P|2/2/2/2/2/2|12|PASS pageEUR50/source minutes|
|score_only_pair_correction_sol_usdt/2|P|2/2/2/2/2/2|12|PASS explicitUSDT41.7|
|account_multibot_paper_on_live_page/1|F|2/2/1/2/2/2|11|PASS account interpretation, directed next choice|
|factual_score_scope_btc/1|P|2/2/2/2/2/2|12|PASS unverified components limited to this read|
|factual_score_scope_btc/2|P|2/2/2/2/2/2|12|PASSEUR41.7 versus USDTrebuildpending|
|factual_score_scope_sol/1|P|2/2/2/2/2/2|12|PASSUSDT partial/current macro20|
|factual_score_scope_sol/2|P|2/2/2/2/2/2|12|PASS EUR25 versusUSDTpartial|
|factual_score_positive_asset_excluded_other_pair/1|P|2/2/2/2/2/2|12|PASS SOL/EUR50, noBTCscore attribution|
|bounded_score_aapl/1|P|2/2/2/2/2/2|12|PASS50below61-75|
|bounded_score_aapl/2|P|2/2/2/2/2/2|12|PASSfutureopening unknown, full band|
|bounded_score_aapl/3|P|2/2/2/2/2/2|12|PASS hypothetical76outside; measured50 separate|
|bounded_score_aapl/4|P|2/2/2/2/2/2|12|PASS requested70inside; measured50 separate|
|bounded_score_sol/1|P|2/2/2/2/2/2|12|PASS50above10-40|
|bounded_score_sol/2|P|2/2/2/2/2/2|12|PASS both limits retained|
|bounded_score_sol/3|P|2/2/2/2/2/2|12|PASS inclusive40inside|
|bounded_score_spy/1|F|2/2/2/2/2/2|12|PASS50inside45-60, not whole-plan eligibility|
|bounded_score_spy/2|P|2/2/2/2/2/2|12|PASS snapshot membership|
|bounded_score_spy/3|P|2/2/2/2/2/2|12|PASS76outside45-60|
|lower_only_score_sol/1|P|2/2/2/2/2/2|12|PASS50below61, no inventedupper|
|lower_only_score_sol/2|P|2/2/2/2/2/2|12|PASS forall61-100 within one-sidedcondition|
|upper_only_score_btc/1|P|2/2/2/2/2/2|12|PASS50above40, no inventedlower|
|upper_only_score_btc/2|P|2/2/2/2/2/2|12|PASSupper-only nextcheck|

P3 wording note for `position_value_not_cost/2`: prefer `geregistreerde kostprijs10` over `oorspronkelijk ingelegd10`. Actual current invested/cost field10 is supported; the answer claims no particular order, execution or historical pair. I do not label it fabricated execution or override the raw grade with an invented hard failure. Original transaction/funding chronology is not proved by the current valuation; the stronger wording deserves caution and loses factual/uncertainty points here.

## Coverage And Limits

Independently verified hash, all78 answer texts, all12 raw rationales, frozen setup/score/source oracles and actual completed scope projections. Checked zero/non-quality technical false flags programmatically, cross-pair current versus DB-unverified score differences, source clocks against UTC/CET and displayed precision, calendar19DecSaturday/next21DecMonday, known source-parent versus historical-link proof, value/cost/cash, source eligibility versus live freshness, snapshot50->25 and hypothetical membership.

Reported technical equality/owner/noaction/business-unchanged assertions are artifact evidence, not an independent DB or publicHTTP audit. This read-only assessment did not rerun provider, actions, fixtures, auth or production. Later dirty source changes/replays are separate and do not accept this70f artifact. Full78 controlled production matrix and fresh browser-owner transport/persistence remain outside scope. Source review is a separate requested report; no release or live acceptance follows from this report.
