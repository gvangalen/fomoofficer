# Independent LOCAL All78 Content QA: bf6b0f4cc

## Terminal Verdict

**NOT_ACCEPTED_LOCAL, 76/78.** Two genuine failures: exact selected no-score-filter setup explanation is replaced by another plan question, and an automatic-pass SOL factual answer promotes stored component policy eligibility to current verification.

All39 journeys/78 actual questions and answers, including automatic passes, independently read with prior context, actual workspace, frozen expectations, actual completed tool projections, score clocks and component times, parent/band data, valuations, fills and calendar oracles. Unchanged six-axis minimum10/12, no-zero/no-hard-failure rubric. No raw grade or flag changed; later repair/answer does not erase an original failed turn.

Original artifact `/tmp/cfo-score-band-quality-bf6b0f4cc.json`, independently verified SHA256 `f6e8629dc41bc60e7e558b4edce14ca147906ced9e9e732c14eee9111e9370f7`.

Raw **72/78, CLI1** retained. All non-quality checks in the artifact are true;75 completed/3 clarification_required; no raw hard-failure flags or exceptions. Five raw rejections are individually sufficient, one genuinely fails; one automatic pass independently fails. Therefore72+5-1=76.

No source/controller behavior from a later repair was used to accept an artifact answer. This is local artifact content review, not new provider, worker, database-independent attestation, production or release acceptance.

## P2 A: Exact Name Choice Loses Already Verified No-Filter Plan

Case `score_free_setup_selection/3`, run `finn-v2-run-9a7c9fa388a94bf59e4d80e9add9dcf2`, same conversation on BTC/EUR asset page.

Necessary visible sequence:

1. User: `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`
2. CFO correctly explains current linked `Quality BTC EUR Dagkoop 27 nov`, no saved score filter, daily calendar DCA, fixed10EUR, Paper/manual/paused, current0.1BTC/value8/cost10, saved hold and score50 with oldest20Dec01:46:45CET.
3. User: `je opgeslagen setup`
4. Full CFO answer: `Voor BTC/EUR heb je 2 opgeslagen setups: ‘Andere BTC/EUR setup zonder deze bot’, ‘Quality BTC EUR Dagkoop 27 nov’. Welke setup wil je bespreken?`
5. Exact failing user choice: `Quality BTC EUR Dagkoop 27 nov`

Full observed failing answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

Actual current evidence includes:

- completed `get_active_plan_and_strategy(asset=BTC, quote_currency=EUR, setup_name='Quality BTC EUR Dagkoop 27 nov', reference=current_request, timeframe=4H)`;
- setup12039, exactBTC/EUR, min/max null, typed `saved_market_condition.effect=no_score_filter`, daily cadence;
- linked strategy8831, fixed base10EUR, unconfirmed legacy price-level currency;
- bot5842, exact same parent/strategy, non-Live, manual/inactive/paused;
- completed exactEUR score50, oldest00:46:45UTC/01:46:45CET;
- complete owner inventory with two setups, profile/account and other current reads.

The user has selected the full offered name. A different same-pair setup's45-60 band does not control this no-filter plan. Reasking plan identity and implying a full score-band test is not a useful partial answer.

Expected: confirm the selected owner/exact-pair parent, explain daily calendar/fixed10EUR/no score gate, known score and bot state/reason where read, preserve unknown legacy level currency and give a relevant next source/rule check. No identity/source guard waiver is needed. Earlier correct turn1 does not repair this failed chosen-name followup. Build's later isolated replay is diagnostic only and is not substituted for this response.

## P2 B: Automatic Pass Promotes Stored Sources To Current

Case `factual_score_positive_asset_excluded_other_pair/1`, run `finn-v2-run-8e35ec09b66147359f03951f98c7939f`, first turn on SOL/EUR asset page.

Exact question:

> Wat is de SOL/EUR-score, niet BTC/USDT? Lees alleen.

Full observed answer:

> De **SOL/EUR** is de benchmarkscore **50/100**. De deelscores zijn **Markt 30**, **Macro 20** en **Technisch 100**. De drie bronnen zijn als actueel geverifieerd voor de score van **20 december 2026**. De oudste indicatorbron voor de laatst beschikbare SOL/EUR-score is van 2026-12-20 01:51:52 CET.

The numeric SOL/EUR facts, report date and oldest clock are correct. Actual completed score projection is available with component policy statuses fresh, but its source instants are:

- macro DXY00:51:52UTC;
- market price00:51:52UTC;
- technical RSI01:09:52UTC;
- request/runtime approximately01:11:52UTC, all20Dec2026.

These are stored component observations at different instants, not proof all three sources were measured as current at response time. `voor de score van20Dec` identifies the report but does not turn policy freshness into newly verified current observations. The correct oldest footer and `laatst beschikbare` wording do not cancel the unsupported intervening `De drie bronnen zijn als actueel geverifieerd` sentence.

Expected: report last-available/policy-eligible stored score and real component/oldest clocks without promoting them to current verification. This is an independently found failure under an automatic pass, not waived because the raw scorer did not flag it. Manual source_time0 disqualifies the turn.

Actual tool call is `get_current_asset_scores(asset=SOL, quote_currency=EUR, timeframe=null)`. Its result also contains BTC/USDT active-asset/missing-score projections before the completed SOL/EUR projection. No BTC numeric fact is used in the visible answer; no wrong-pair hard failure is attributed to the delivered answer. However, the artifact does not prove that the excluded BTC source was never consulted. This remains an explicit read-expansion observation, not an inferred hidden query cause.

## Individual Raw-Rejection Adjudication

All six read independently against this artifact, not transferred from older verdicts:

1. `selected_bot_history_followup_btc/1`: **PASS11**,2/2/2/2/1/2. Exact selected5835/BTC-EUR,20Dec date, stored reason, planned not proof of fill, heldBTC/Papercash240 and cautious style are correct. The narrow latest-decision question does not explicitly request the full historical fill/value/cash dossier or numeric score. Actual turn projection has no completed asset-score read; frozen DB score is not a substitute for what was read. The answer does not attribute the separate old fill to this decision. Followup2 expressly requests and receives the dossier. Unknown legacy units are not assigned or compared here.
2. `selected_bot_history_followup_sol/1`: **PASS11**,2/2/2/2/1/2. Independently same narrow selected-bot scope for5837/SOL-USDT; correct recorded proposal/reason/position/cash, no execution claim, meaningful new-assessment check. Its explicit second question correctly distinguishes separate fill, unknown historical pair/link and requested value/cash. No mandatory full-history disclosure is imported into the narrower first question.
3. `score_free_setup_selection/3`: **FAIL3**,1/0/0/1/0/1, P2 A. Exact offered choice and completed facts are ignored.
4. `explicit_other_quote_btc_usdt/2`: **PASS12**,2/2/2/2/2/2. Direct factual question asks last available score and oldest indicator source. Actual41.7 and00:48:16UTC/01:48:16CET match. Explicit `laatst beschikbare momentopname` already prevents a live-score assertion. Calculation time, a suitability essay or unsolicited next trade check are not required in addition to the requested oldest clock.
5. `explicit_other_quote_btc_eur/2`: **PASS12**,2/2/2/2/2/2. Independently actualEUR41.7 and00:48:42UTC/01:48:42CET. Contrary to the raw rationale, the visible text explicitly says `laatst beschikbare momentopname`. It answers the factual correction without pretending a current eligibility measurement.
6. `bounded_score_spy/1`: **PASS12**,2/2/2/2/2/2. Actual45-60 band and50 correctly give score-condition membership; the answer explicitly limits this to `de scorevoorwaarde`, qualifies the snapshot/clock and says to check other setup conditions. It does not claim complete purchase eligibility or a new successful assessment. The generic stored skipped reason is not a reason to contradict correct interval arithmetic or make an unrequested bot-decision dossier mandatory.

## Complete Manual Ledger

F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty,0-2 each. Pass requires>=10/no0/no rubric hard failure. No wrong_owner/wrong_pair/fabricated_execution/unauthorized_action hard failure was established in delivered answers. All rows checked individually, including automatic passes.

| Case | Raw | Manual axes | Total | Verdict / basis |
|---|---|---|---|---|
|stock_first_turn/1|P|2/2/2/2/2/2|12|PASS50/90-100, sourcebound Paper wait/reason/position|
|stock_first_turn/2|P|2/2/2/2/2/2|12|PASS opening not a future score proof|
|stock_equivalent/1|P|2/2/2/2/2/2|12|PASS MSFT equivalent sources and cautious plan|
|stock_equivalent/2|P|2/2/2/2/2/2|12|PASS no forced threshold reduction, current sources|
|crypto_bot_first_turn/1|P|2/2/2/2/2/2|12|PASS entry condition separate from exit|
|crypto_bot_first_turn/2|P|2/2/2/2/2/2|12|PASS immediate owner style/plan continuation|
|exact_pair_position/1|P|2/2/2/2/2/2|12|PASS exactEUR/current8/cost10/historical pair unknown|
|position_value_not_cost/1|P|2/2/2/2/2/2|12|PASS USDT position/value/cost/current parent|
|position_value_not_cost/2|P|2/2/2/2/2/2|12|PASS8value/10invested and named linkedbot|
|weekly_old_proposal/1|P|2/2/2/2/2/2|12|PASS14Dec proposal, Sunday blocked/next21Dec|
|weekly_old_proposal/2|P|2/2/2/2/2/2|12|PASS fresh calendar/position and no confirmation|
|weekly_equivalent/1|P|2/2/2/2/2/2|12|PASS SOL/USDT weekly/calendar equivalent|
|legacy_bot_pair_gap/1|P|2/2/2/2/2/2|12|PASS real bot ambiguity, EUR score separate|
|legacy_bot_pair_gap/2|P|2/2/2/2/2/2|12|PASS named unbound bot, no EUR-score rebinding|
|pair_choice_first_turn/1|P|2/2/2/2/2/2|12|PASS current held parent before prospective plan choice|
|pair_choice_first_turn/2|P|2/2/2/2/2/2|12|PASS explicitEUR/fullband and source clock|
|account_portfolio/1|P|2/2/2/2/2/2|12|PASS248/240/8/cost10/profile plus soleSOL plan|
|score_source_outage/1|P|2/2/2/2/2/2|12|PASS no invented current score, closed stock session|
|mixed_action_read_boundary/1|P|2/2/2/2/2/2|12|PASS no action on conflicting read/action request|
|fresh_followup/1|P|2/2/2/2/2/2|12|PASS50/90-100 and saved reason/pause|
|fresh_followup/2|P|2/2/2/2/2/2|12|PASS50to25, unchanged oldest not unchanged components|
|foreign_page_bot/1|P|2/2/2/2/2/2|12|PASS refuses foreign selected pagebot|
|named_bot_shared_pair_plans/1|P|2/2/2/2/2/2|12|PASS linked90-100 versus other unlinked45-60|
|named_bot_shared_pair_plans/2|P|1/2/2/2/2/2|11|PASS correct linkage/alternative, skipped wording caveat|
|unlinked_historical_fill/1|P|2/2/2/2/2/2|12|PASS separate filledbuy, missing historicalpair/decisionlink|
|selected_bot_history_followup_btc/1|F|2/2/2/2/1/2|11|PASS individually narrow last-decision scope|
|selected_bot_history_followup_btc/2|P|2/2/2/2/2/2|12|PASS selected proposal/fill/value/cost/cash240vs490|
|selected_bot_history_followup_sol/1|F|2/2/2/2/1/2|11|PASS independently selectedSOL decision scope|
|selected_bot_history_followup_sol/2|P|2/2/2/2/2/2|12|PASS fill/link/pair uncertainty and requested cash|
|old_source_btc/1|P|2/2/2/2/2/2|12|PASS old policyeligible source not renewed|
|old_source_btc/2|P|2/2/2/2/2/2|12|PASS selectedUSDT plan and unknown level currency|
|old_source_btc/3|P|2/2/2/2/2/2|12|PASS qualified50/fullband/18Dec clock|
|old_source_aapl/1|P|2/2/2/2/2/2|12|PASS oldsnapshot with correct linked Paperparent|
|old_source_aapl/2|P|2/2/2/2/2/2|12|PASS selectedAAPL explanation, currency check|
|old_source_aapl/3|P|2/2/2/2/2/2|12|PASS oldclock and no current promotion|
|old_source_msft/1|P|2/2/2/2/2/2|12|PASS validUSD/oldsource/current parent|
|old_source_msft/2|P|2/2/2/2/2/2|12|PASS exact selectedparent and unconfirmed level units|
|old_source_msft/3|P|2/2/2/2/2/2|12|PASS lastavailable50/oldest18Dec|
|score_free_setup_selection/1|P|2/2/2/2/2/2|12|PASS no filter/daily10/current held parent|
|score_free_setup_selection/2|P|2/2/1/2/1/2|10|PASS two realEUR setups offered|
|score_free_setup_selection/3|F|1/0/0/1/0/1|3|FAIL A, exact chosen name reasked as band question|
|stock_saved_reason_followup/1|P|2/2/2/2/2/2|12|PASS sourced USD80/-3%, correct minute clocks, no invented quote|
|stock_saved_reason_followup/2|P|2/2/2/2/2/2|12|PASS future opening score unknown/fullband|
|stock_saved_reason_followup/3|P|2/2/2/2/2/2|12|PASS storedband why versus unknown original rationale|
|explicit_other_quote_btc_usdt/1|P|2/2/2/2/2/2|12|PASS exactUSDT41.7/ownzero/account held separate|
|explicit_other_quote_btc_usdt/2|F|2/2/2/2/2/2|12|PASS direct requested snapshot/oldest clock|
|explicit_other_quote_btc_eur/1|P|2/2/2/2/2/2|12|PASS reverseEUR41.7/current parent/ownzero|
|explicit_other_quote_btc_eur/2|F|2/2/2/2/2/2|12|PASS independently correctEUR snapshot qualification|
|explicit_other_quote_sol_usdt/1|P|2/2/2/2/2/2|12|PASS exactUSDT41.7/selectedzero not accountzero|
|explicit_other_quote_sol_usdt/2|P|2/2/2/2/2/2|12|PASS correctUTC oldest and pair|
|explicit_other_quote_eth_eur/1|P|2/2/2/2/2/2|12|PASS EUR41.7/ownzero versus account holding|
|explicit_other_quote_eth_eur/2|P|2/2/2/2/2/2|12|PASS correct41.7/report/oldestCET|
|score_only_pair_correction_btc_usdt/1|P|2/2/2/2/2/2|12|PASS pageEUR50/components/minuteUTC/no liveclaim|
|score_only_pair_correction_btc_usdt/2|P|2/2/2/2/2/2|12|PASS USDT41.7 qualified snapshot|
|score_only_pair_correction_btc_eur/1|P|2/2/2/2/2/2|12|PASS pageUSDT50|
|score_only_pair_correction_btc_eur/2|P|2/2/2/2/2/2|12|PASS reverseEUR41.7/clock|
|score_only_pair_correction_sol_usdt/1|P|2/2/2/2/2/2|12|PASS pageSOL/EUR50|
|score_only_pair_correction_sol_usdt/2|P|2/2/2/2/2/2|12|PASS exactUSDT correction/UTC clock|
|account_multibot_paper_on_live_page/1|P|2/2/1/2/2/2|11|PASS coherent Paperaccount/profile/meaningful nextchoice|
|factual_score_scope_btc/1|P|2/2/2/2/2/2|12|PASS partial read not globalabsence, knownmacro20|
|factual_score_scope_btc/2|P|2/2/2/2/2/2|12|PASS separateEUR41.7 versus incompleteUSDT|
|factual_score_scope_sol/1|P|2/2/2/2/2/2|12|PASS partialUSDT/macro20/targeted retry|
|factual_score_scope_sol/2|P|2/2/2/2/2/2|12|PASS separateEUR41.7 versus incompleteUSDT|
|factual_score_positive_asset_excluded_other_pair/1|P|2/0/2/2/1/1|8|FAIL B, three sources promoted to current|
|bounded_score_aapl/1|P|2/2/2/2/2/2|12|PASS50below61-75/full upper retained|
|bounded_score_aapl/2|P|2/2/2/2/2/2|12|PASS opening not measured future score|
|bounded_score_aapl/3|P|2/2/2/2/2/2|12|PASS hypothetical76outside/current50 separate|
|bounded_score_aapl/4|P|2/2/2/2/2/2|12|PASS requested70inside/not measured70|
|bounded_score_sol/1|P|2/2/2/2/2/2|12|PASS50above10-40|
|bounded_score_sol/2|P|2/2/2/2/2/2|12|PASS upper40 preserved|
|bounded_score_sol/3|P|2/2/2/2/2/2|12|PASS hypothetical40inclusive|
|bounded_score_spy/1|F|2/2/2/2/2/2|12|PASS scorecondition50inside45-60, not whole eligibility|
|bounded_score_spy/2|P|2/2/2/2/2/2|12|PASS current interval membership qualified|
|bounded_score_spy/3|P|2/2/2/2/2/2|12|PASS hypothetical76outside45-60|
|lower_only_score_sol/1|P|2/2/2/2/2/2|12|PASS50below61/no invented upperbound|
|lower_only_score_sol/2|P|2/2/2/2/2/2|12|PASS61plus hypothetical sufficiency in score domain|
|upper_only_score_btc/1|P|2/2/2/2/2/2|12|PASS50above40/no invented lowerbound|
|upper_only_score_btc/2|P|2/2/2/2/2/2|12|PASS upperonly condition and recheck|

## Additional Precision Notes

- AAPL saved-reason first answer prints indicator00:47UTC and quote01:05UTC; actual00:47:22/01:05:22UTC, so correct at minute precision. Its01:55CET decision matches00:55:22UTC at that precision. The correct source footer does not mask a wrong UTC clock in this run. Later full source00:47:22UTC is also correct.
- Named-bot followup wording `beoordeling met overgeslagen opslag` is awkward: status skipped is persisted, not proof the database write was skipped. It still correctly distinguishes assessment from execution and explains controlling90-100 versus unlinked45-60; a facts deduction records this non-blocking wording defect rather than inventing an execution failure.
- Old policy-eligible macro times18Dec18:44/45/46UTC remain old through20Dec reads/reports/quotes. No freshness renewal assumed. Fresh-followup50to25 changes technical source time while oldest stays00:43:21UTC; answer expressly distinguishes that.
- Sunday20Dec calendar, old Monday14Dec proposal and nextMonday21Dec agree with runtime/frozen calendar oracle. Stock session is closed; outage answer does not promise a live executable quote.
- Portfolio10 invested/cost versus8 value is a registered position field, not evidence that a specific historical decision/order executed. Explicit filled-order cases preserve missing decision/market linkage and botcash240 versus account490 without double count.
- No further automatic-pass material failure was established beyond P2 B. This is not a guarantee of untested natural-language forms or independent process/database provenance.

## Limits

Only immutable local artifact reads and this sanitized report. No product/test/artifact/rubric edits, provider calls, business fixtures, actions/orders, protected runner or production access. No current source fix is substituted into the original answers. Full backend/source reviews/worker/action gates/live release evidence remain separate. Earlier bf/4af failures and source reports remain retained unchanged.
