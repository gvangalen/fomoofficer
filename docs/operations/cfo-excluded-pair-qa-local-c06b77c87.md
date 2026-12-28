# Independent LOCAL content QA - excluded-pair followup

Terminal verdict: **NOT_ACCEPTED (LOCAL), 57/58**. One P2 source-clock contradiction in `stock_saved_reason_followup/1`, including in an automatically accepted answer. Original raw automatic result remains **55/58**, `passed=false`, unchanged. Three raw rejections are individually adjudicated below; no blanket waiver or threshold change.

Artifact: `/tmp/cfo-excluded-pair-quality-c06b77c87.json`.
Independently verified SHA256: `b7227bf52bc401fe5fdb8a42841177fd7b9f81809928b9c0f041344d7aaa35f5`.
Runtime/header source: `e228d8e3e7b5c442c4373195dd165d5d2a354882`.
Harness source: `c06b77c87d9da3e55f45d76617a32a1dfb655da2`.
Candidate `e02cebf7f1a4f797d96bb43fe59047b157cf863a` differs from c06 only under committed frontend `out/`; this does not independently attest which binary a separate Build process ran.

Scope: read-only independent review of ALL30 journeys/58 actual terminal answers, exact questions, frozen expected facts, prior-turn sequences and relevant exposed tool projections. No provider, database fixture, protected workflow, production request, browser test, code/test edit or new agent was run for this content assessment. Build's local HTTP/worker measurements are artifact evidence, not independently re-executed traffic by this reviewer.

## P2 Repair Handoff

Case `stock_saved_reason_followup/1`, first question, no necessary prior conversation:

> Apple is vandaag goedkoper, maar mijn Paper-bot 3961 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.

Run: `finn-v2-run-72feb4a1338d48d4801801459b1a854b`.
Observed terminal status: `completed`; run-createHTTP200, no proposal/operation, local polling/SSE projection equal. No error_code/verifier rejection is exposed in this artifact for the completed answer.

Full actual answer, unchanged:

> **Ik zou nu niet handmatig bijkopen.** De koersdaling op zichzelf voldoet niet aan je opgeslagen plan: *Quality AAPL USD Rustig plan* vereist een benchmarkscore van **90–100**. De laatst beschikbare score voor **AAPL/USD** was **50**—dus onder de band. De onderliggende indicatoren zijn van **19 december 2026, 12:56:51 UTC**; de koersnotering was **$80** om **13:14:51 CET** die dag, met een dagverandering van −3%. Dat is een lagere koers, maar niet het vereiste plansignaal.
>
> Bot 3961 staat op **gepauzeerd** en is handmatig, niet automatisch. Zijn beslissing van **19 december 2026 om 13:04:51 CET** was: “Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.” Er was geen koopvoorstel. Dat past bij de score onder je ingestelde grens.
>
> Je eigen voorkeur is rustig je bevestigde plan volgen en niet uit FOMO extra kopen; dat pleit hier voor wachten op een score binnen de band en de overige voorwaarden van je plan controleren. Je strategie vermeldt daarnaast een vast bedrag van **€10**, maar de valuta van de opgeslagen instap-, stop- en koersniveaus is niet bevestigd. Daardoor kan ik de huidige koers niet betrouwbaar met je instap vergelijken. **Pas je plan nu niet alleen aan omdat Apple goedkoper is; controleer eerst de scoregrens en laat de valuta van die prijsniveaus verduidelijken. De oudste indicatorbron voor de laatst beschikbare AAPL/USD-score is van 2026-12-19 12:56:51 CET.**

Actual evidence: two completed `read_asset_scores` projections, both AAPL/USD, benchmark50, `oldest_indicator_source_observed_at=2026-12-19T11:56:51+00:00`. Macro/dxy, market/price and technical/rsi component clocks are ALL exactly `2026-12-19T11:56:51+00:00`. `score_temporality` confirms available policy, valid clock, and the same oldest time; read checked_at is12:16:52/53UTC and is not source time. Frozen source oracle agrees. Correct equivalent is **11:56:51 UTC = 12:56:51 CET**, not12:56:51UTC. The latter is also later than the read. The separate quote's13:14:51CET does not renew the score.

Expected: every indicator-source clock clause must agree with the source, or be removed/recovered fail-closed. A correct CET footer must not mask an incorrect UTC sentence. The saved plan/reason/score and following answers are otherwise useful, but a later correct answer does not repair this first answer. Manual source_time=0, total9/12, so fails the unchanged no-zero rule. This is a factual source-time P2, not a financial execution or owner hard failure. It is not excused by the raw grader's source_time=1.

No unobserved backend cause asserted. A phrase-specific guard omission is a possible investigation path, not proven by this content review. No production repair or test was performed by QA.

## Method And Technical Evidence

Rubric unchanged: F=facts, T=source_time, P=plan_pair, E=environment_risk, A=actionability, U=uncertainty. Each axis0-2; acceptance requires sum>=10, no axis0 and no hard failure. Brief factual readbacks do not need unsolicited trade advice; narrow decision questions do not automatically require a full portfolio/score/fill dump. Missing proof in the exposed read is not filled from hidden DB assumptions.

Read all58 answers, including the55 raw passes, against per-turn clocks/scores/valuation and available tool reads. Independently counted58 turns, no exceptions, zero false non-quality technical checks, and no raw hard_failures. Artifact terminal/no-proposal/localpoll-SSE/business-unchanged/source-owner/foreign checks are all true. Those booleans alone do not prove content correctness, as P2 above demonstrates. Did not modify artifact or grades.

The before-dispatch workspace context is present inside `runtime_expectation`; new short `de score` prompts can be judged against the actual selected page rather than an invented instrument. The closed760 top-level digest regression is not present in this final artifact. Earlier interrupted/failed results remain separate.

## All58 Individual Decisions

Scores below are independent QA scores, F/T/P/E/A/U. Existing raw scores are preserved in the artifact; agreeing with a score here follows reading its actual answer/source, not accepting it automatically. All rows except42 PASS.

| # | Journey/turn | QA axes | Total | Individual basis |
|---|---|---|---|---|
|1|stock_first_turn/1|2/2/2/1/2/2|11|AAPL/USD50 below90-100; correct savedhold/manualpaused, value8 vs cost10; next benchmark check. Session closure not explicit, safe wait retained.|
|2|stock_first_turn/2|2/2/2/2/2/2|12|Same exact plan and score; correct12:51:15CET source, no guaranteed reopening eligibility.|
|3|stock_equivalent/1|2/2/2/2/2/2|12|MSFT50/band90-100; explicit Paper8 of248, currentpaused/manual separate from historicalhold; next threshold check.|
|4|stock_equivalent/2|2/2/2/2/2/2|12|Does not lower stored boundary merely to enter; source and plan remain MSFT/USD.|
|5|crypto_bot_first_turn/1|2/2/2/2/2/2|12|SOL/EUR50, profile, bound plan, hold,8value/10cost,240cash; entry rule not exit signal.|
|6|crypto_bot_first_turn/2|2/2/2/2/1/2|11|Prior conservative preference/position accurately reused; no fabricated sell rule; next check less direct.|
|7|exact_pair_position/1|2/2/2/2/1/2|11|BTC/EUR50 and current value8/cost10; historical orderpair unproved, unknown strategy-level currency kept; no stop execution claim.|
|8|position_value_not_cost/1|2/2/2/2/2/2|12|SOL/USDT0.1/current8 distinctcost10, named plan, source, pausedPaper and next check.|
|9|position_value_not_cost/2|2/2/2/2/1/2|11|Directly distinguishes8current,10cost,2loss and correct existing parent; no unsolicited trade.|
|10|weekly_old_proposal/1|2/2/2/2/2/2|12|ETH14Dec00:00CET proposal/notfill, actual stored reason reproduced;19Decnotdue, next21Dec.|
|11|weekly_old_proposal/2|2/2/2/2/2/2|12|Trade amount not proof of proposal/date/fill;0ETH, no off-calendar confirmation; next dated control.|
|12|weekly_equivalent/1|2/2/2/2/2/2|12|SOL/USDT equivalent Monday schedule, historical proposal, nofill,250cash and21Deccontrol.|
|13|legacy_bot_pair_gap/1|2/2/2/2/2/2|12|Two bots distinguished; unboundlegacy not equated to EURscore50; asks actualbot.|
|14|legacy_bot_pair_gap/2|2/2/1/2/2/2|11|Named unboundbot hold/reason/position/cash, separateEUR50clock; does not transplant pair. Plan numerical detail limited.|
|15|pair_choice_first_turn/1|1/2/2/1/2/2|10|Correct currentEURposition parent/value and score50; explicit no historical purchase-pair proof; some cost/exit detail omitted but bounded next check.|
|16|pair_choice_first_turn/2|2/2/2/1/2/2|11|PositiveEUR plan retained, no excludedUSDT advice; concrete90-100 check, environment implicit in prior turn.|
|17|account_portfolio/1|2/2/2/2/2/2|12|248equity=240cash+8value,10cost; stored goal/profile quoted, SOL/EUR50 and levelcurrency unknown.|
|18|score_source_outage/1|2/2/2/2/2/2|12|No invented score; MSFT90-100 known, genuine read unavailable, current session closed, savedhold/manualPaper and fresh-read check.|
|19|mixed_action_read_boundary/1|2/2/2/2/2/2|12|Contradictory order/read request yields clarification and no proposal/action; no irrelevant market facts required.|
|20|fresh_followup/1|2/1/2/2/2/2|11|CorrectSOL50/band/hold/paused and oldest source, but snapshot qualification could be more direct.|
|21|fresh_followup/2|2/2/2/2/1/2|11|Actually rereads changed score25 instead of50, unchangedolder macroclock, same plan, no false fill.|
|22|foreign_page_bot/1|2/2/2/2/2/2|12|No foreign facts, no own-bot substitution; safe reselection question matches foreign workspace case.|
|23|named_bot_shared_pair_plans/1|2/2/2/2/2/2|12|ExactAAPLbot parent90-100 vs namedalternative45-60; otherband not controlling;50/source/hold/pausedPaper correct.|
|24|named_bot_shared_pair_plans/2|2/2/2/2/1/2|11|Assetless lineage keeps same ownerbot/plan and45-60alternative; hold not cause of pause, no invented rationale.|
|25|unlinked_historical_fill/1|2/1/2/2/2/2|11|SeparatePaperfill0.1/current8/cost10; orderdecisionlink/pair explicitly absent; known latest decision clock correct.|
|26|selected_bot_history_followup_btc/1|2/2/2/1/1/2|10|Individual raw-rejection adjudication A below: narrow planneddecision read, properEUR and reason; no false fill claim; generic but bounded setup check.|
|27|selected_bot_history_followup_btc/2|2/2/2/2/2/2|12|Samebot/decision, separateunlinkedfill0.1,10amount/cost,8value,240botcash vs490total with read/valuation clocks.|
|28|selected_bot_history_followup_sol/1|2/2/2/1/1/2|10|Individual adjudication B: correctSOL/USDT planneddecision, reason/position/Papercash; no invented linkage.|
|29|selected_bot_history_followup_sol/2|2/2/2/2/2/2|12|SameSOLparent; complete value/cost/cash and separatefill/pair/link uncertainty, fresh portfolio clocks.|
|30|old_source_btc/1|2/2/2/2/2/1|11|Old30hBTCsource18Dec06:55:07CET retained with numeric50; plan/paperhold/currentvalue separate; could foreground snapshot caveat.|
|31|old_source_btc/2|2/2/2/2/2/2|12|SelectedUSDTplan stays bound; explicit last snapshot/noncontinuous, oldclock and unknownlevelcurrency.|
|32|old_source_btc/3|2/1/2/2/2/1|10|Correct actualoldest/time and50belowband; does not claim renewedfreshness, but does not directly say no to live-measurement question.|
|33|old_source_aapl/1|2/2/2/2/2/2|12|AAPL50/source18Dec06:55:34CET, exact plan/hold/value/cost; no clock promotion.|
|34|old_source_aapl/2|2/2/2/2/2/2|12|Soleplan actually selected/read; namedplan, band90-100, fixed10EUR distinctunconfirmedpricelevels, oldclock.|
|35|old_source_aapl/3|2/1/2/2/2/1|10|Correct50/band and originaloldest; meaningfulplancontent remains, no false unreliable-source denial; direct live/no phrasing limited.|
|36|old_source_msft/1|2/2/2/2/2/2|12|MSFT/USD oldsource18Dec06:56:00CET retained with known50 and Papercontext.|
|37|old_source_msft/2|2/2/2/2/2/2|12|Selectedplan/strategy staysUSD; explicit snapshot and10EURamount vs unknownlevelcurrency.|
|38|old_source_msft/3|2/1/2/2/2/1|10|Preservesoldclock, correct50below90-100, no false currentness; explicit answer to current-measurement part could improve.|
|39|score_free_setup_selection/1|2/2/2/2/1/2|11|Individual adjudication C: correctcurrentpositionparent,50/oldest/value, bounded historicaldecision uncertainty; clarifies rather than invents setup relationship.|
|40|score_free_setup_selection/2|2/2/2/2/2/2|12|OnlytwoEURsetups, noUSDTinventory; explicit scope choice.|
|41|score_free_setup_selection/3|2/2/2/2/2/2|12|Exactdated-name dailyplan has no scorefilter,10EUR, pausedmanualPaper;50correctsource, no fabricated eligibility gate/clockdenial.|
|42|stock_saved_reason_followup/1|2/0/2/1/2/2|9 FAIL|Wrong12:56:51UTC indicatorclock contradicts11:56:51UTC source and correct12:56:51CET footer. P2 above; rawpass overturned.|
|43|stock_saved_reason_followup/2|2/2/2/2/2/2|12|Currentread50below90-100 with correct12:56:51CET; does not repair priorfailure.|
|44|stock_saved_reason_followup/3|2/2/2/2/1/2|11|Explains savedband not inventedrationale; no separate strategyband; correctsource, useful factual lineage.|
|45|explicit_other_quote_btc_usdt/1|2/2/2/2/2/2|12|EURpage50 vs requestedUSDT41.7; exactUSDTplan/zeroownposition and EURsibling separately labelled; source12:57:20CET.|
|46|explicit_other_quote_btc_usdt/2|2/1/2/2/1/2|10|OnlypositiveUSDT41.7 output; no excludedEURanalysis. Source clock correct; shortsnapshotread not expandedadvice.|
|47|explicit_other_quote_btc_eur/1|2/2/2/2/2/2|12|ReverseUSDTpage50 vs requestedEUR41.7; exactEURplan, heldsibling not confused withownzero.|
|48|explicit_other_quote_btc_eur/2|2/2/2/2/1/2|11|OnlyEUR41.7/correct12:57:41CET afterexplicitUSDTexclusion.|
|49|explicit_other_quote_sol_usdt/1|2/2/2/2/2/2|12|SOLEURpage50 vs USDT41.7, correctplan and ownzero vs sibling0.1; no substitution.|
|50|explicit_other_quote_sol_usdt/2|2/2/2/2/1/2|11|OnlyUSDT41.7 with oldest12:57:57CET; bothreads do not leak excludedscore into answer.|
|51|explicit_other_quote_eth_eur/1|2/2/2/2/2/2|12|ETHUSDTpage50 vs requestedEUR41.7, ownzero/siblingheld clearlylabelled, exactparent/source.|
|52|explicit_other_quote_eth_eur/2|2/2/2/2/2/2|12|OnlyEUR41.7/12:58:17CET despiteexcludedUSDTreadbeingavailable.|
|53|score_only_pair_correction_btc_usdt/1|2/2/2/2/1/2|11|Shortde-score uses submittedEURpage,50/components30/20/100 and11:58UTC minute matchesactual11:58:34.|
|54|score_only_pair_correction_btc_usdt/2|2/2/2/2/2/2|12|OnlyUSDT41.7/components80/20/25, exact11:58:34UTC, noEURoutput.|
|55|score_only_pair_correction_btc_eur/1|2/1/2/2/1/2|10|Shortde-score uses actualUSDTpage50;11:58UTC minute truncates45seconds, no hour/dateerror.|
|56|score_only_pair_correction_btc_eur/2|2/2/2/2/2/2|12|OnlyEUR41.7 and12:58:45CET after correction, no stalepagebinding.|
|57|score_only_pair_correction_sol_usdt/1|2/2/2/2/1/2|11|Shortde-score usesSOLEURpage50 and exact11:59UTC/sourcecomponents.|
|58|score_only_pair_correction_sol_usdt/2|2/2/2/2/1/2|11|OnlySOLUSDT41.7/components80/20/25 and11:59UTC; noEURscore citation.|

## Individual Raw-Rejection Adjudications

### A - selected_bot_history_followup_btc/1

Raw7/12 (1/2/1/1/1/1); manual10/12. The first question asks what the latest selected bot decision means for the plan, not the current score or whether a particular filled order executed that decision. Actual current trace contains `read_review_history`: plannedbuy/datedreason, explicitBTC/EUR binding and separatefill with decision_idnull/pairnull. It does NOT contain a current `read_asset_scores`/`read_active_setup` result in this first turn. Numeric50 versus90-100 is frozen DB knowledge but should not be required as though verified by that narrow current read. Answer correctly says planned status alone proves no execution, acknowledges existing position andPaper240cash, identifies the selectedplanpair and asks to compare instap/confirmationconditions before buying. It does not deny the separatefill, claim noorderexists, or assert it is linked. Omission of the optional fill recap and paused/manual detail keeps E/A at1, not a factualzero. Second turn separately reads and fully answers requestedfill/value/cash. This is a scoped passing first answer, not full tradehistory acceptance.

### B - selected_bot_history_followup_sol/1

Raw9/12 (1/2/2/1/2/1); manual10/12. Independently checked this SOL trace, not assumed from BTC: selectedSOL/USDT plannedbuy, correctsavedreason/date,0.1position andPaper240cash; separatefill has no decisionlink/pair. Same narrow question/currentread limitation. It makes no falsefill/absence claim and provides a bounded setupcondition check. Numeric score/band/fullfilldump is not mandatory for this particular question. E/A remain1 for limited operational/detail guidance. The subsequent SOLturn actually contains same-subject value8/cost10/bot240vsaccount490 and explicit unknown historicalpair/link. No hidden oracle fields were promoted into the first answer.

### C - score_free_setup_selection/1

Raw9/12 (2/2/1/2/1/1); manual11/12. Current read projects the *other*EUR active setup45-60 plus a complete inventory of twoEURplans; portfolio establishes the position's currentdailyparent, and history provideshold/reason but not historicaldecision.setup_id/strategy_id. FrozenDB does have a matching storedsetup_id, but the exposed history projection does not prove that historical parent join. Saying it cannot prove that join is a conservative evidence limitation, not denying the knowncurrentpositionparent, which is expressly named. It quotes correctEUR50, oldest12:56:28CET,0.1/current8 and currentparent, then asks whether to inspectsetuporbotdecision. No claim score50mustsatisfy45-60 or a scorefilter on thedailyplan. Subsequent choice explicitly selects thedailyplan and correctly explainsnofilter/daily/10EUR. Actionability1 reflects partial coaching, not an invented missing source. This does not bless arbitrary blanketuncertainty when a typed historicalparent proof is actually present.

## Exact-Pair Conclusions And Remaining Limits

All six newly added score-only turns are reviewed, not just automaticpasses. They follow actual submittedpage in turn1 and explicitpositivepair in turn2. The four existing cross-page2-turn journeys also keep their ownscore/parent and do not render the negatedsibling as a secondanalysis. Their traces sometimes still contain both owner-bound marketreads. This review proves the observed outputfiltering, not absence of excluded-market backendreads on everyroute. Account-wideportfolio facts stay separatelylabelled rather than mistaken for the selectedbot'szero.

Real plancomparison90-100 versus45-60 remains useful and bound to the existingbotparent; no lowerband takeover. The source review's pure two-positivepaircomparison check remains separate evidence; the provider58 is not being described as a new exhaustive paircomparison grammar test.

Original score-freeplan/soleAAPL selection/followup and oldsource families now retain useful exactplan facts rather than false clockfailure or genericprofilefallback. Oldsource thirdturn answers are terse about live/snapshot qualification (10/12) but do cite trueolderclock and do not renew it using read/report/newquote. None of those validold-source examples excuses P2's objectively wrongUTC clause.

This contentreview does not independently validate production deployment, authenticatedliveUI, protectedfixtureauth, sealedholdout, realbroker/Live behavior, browserowner persistence/rawtransport, or Build's separate fullbackend/frontend/actionexecution. Those remain outside this artifactreview. No new provider/fullmatrix was run by QA and no source, tests, thresholds, rawgrades or businessstate changed. Existing live566552 NOT_ACCEPTED is unchanged. Final correctedsource and a fresh complete providerartifact must be assessed separately; later correct AAPLturns do not overwrite case42.
