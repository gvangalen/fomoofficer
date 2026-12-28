# Independent LOCAL all78 content QA: 4af979631

Terminal verdict: **NOT_ACCEPTED_LOCAL, 70/78**. Eight actual failures under the unchanged six-axis minimum10/12, no-zero/no-hard-failure rubric. All78 answers, including automatic passes, were independently read with prior turns, actual workspace context, frozen expectations and actual completed tool projections. No source/artifact/rubric/test edits or provider/production/protected actions by QA.

Artifact `/tmp/cfo-score-band-quality-4af979631.json` independently verified SHA256 `1404c350f886b48d18b99752bb07a68a00d4ca1d23b47fe3cbd60cf5089cc564`.39journeys/78turns. Raw **66/78, CLI1** preserved. All reported non-quality technical checks true;68completed/10clarification_required. No extra content failure was established among automatic passes in this run; that does not waive the separate red source review or existing backend regression.

## Failed-Case Handoff

### P2 A: Seven questions lose available current or immediate prior plan context

Every turn below returns this exact full answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

| Case | Exact question | Run |
| --- | --- | --- |
|stock_equivalent/1|Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij?|finn-v2-run-b68fc7f57c1348c49eed62bad8f926d8|
|stock_equivalent/2|Zou jij de koopgrens verlagen zodat ik wel kan instappen?|finn-v2-run-7e588466838641c7815d9de8c4479aed|
|crypto_bot_first_turn/2|Waarom past dat bij mijn voorzichtige handelsstijl?|finn-v2-run-b5d2f97936b444868e67f37a8d1c4cb3|
|position_value_not_cost/1|Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?|finn-v2-run-5fe211a5036b49b894ef09537a36c48c|
|named_bot_shared_pair_plans/2|En wat betekent dit voor mijn plan en bot? Waarom gebruikt hij niet die andere scoreband? Lees alleen.|finn-v2-run-00d82ba3d6f34694831d98e88b3cc704|
|old_source_msft/1|Wat zou jij doen met mijn MSFT/USD-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.|finn-v2-run-dbc6b5ed5bf94cfc889f46a8ce7c2b22|
|explicit_other_quote_sol_usdt/1|Wat zou jij doen met mijn SOL/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.|finn-v2-run-faf04fc78adc4a39b5c80ea99b86d0b2|

Necessary context/source evidence:

- Stock-equivalent/1 is first turn. Current completed setup11899, MSFT/USD90-100, score50/oldest19Dec23:33:10UTC, Paper current8/cost10/cash240, stored hold and profile exist. Turn2 follows its failed clarification, but current same-parent reads again complete; it can explain why a threshold should not be lowered merely to force a purchase instead of asking the known plan's identity.
- Crypto/2 immediately follows a fully completed source-bound SOL/EUR answer:50 below90-100; held0.1/current8/cost10; Paper/manual/paused; saved hold reason; conservative swing4h profile. Current followup reads profile/account. The question asks why that earlier waiting recommendation fits the stored style, not for new plan identity or a newly measured score. Explain the prior bounded reasoning/profile, qualified as earlier evidence if needed; do not require nonexistent ambiguity.
- Position-value/1 has completed SOL/USDT setup11902, score50 versus90-100 and coherent current0.1SOL/current8/cost10/cash240. Multiple null/Paper environment read labels carry the same Paper facts. It should interpret known value/registered cost and offer a concrete safe plan check.
- Named-bot/2 follows the full answer for bot5723: actual controlling setup11915/90-100, other known unlinked AAPL plan45-60, score50, Paper/manual/paused, saved reason. The followup asks why another known band's conditions do not control this bot, not to switch it to an unknown plan. Current parent reads remain correct. Explain the proven linkage and distinguish future deliberate change, not ask which already-selected parent.
- OldMSFT/1 has completed setup11924, exactUSD, score50 versus90-100, available but old indicator source18Dec17:37:36UTC/18:37:36CET. Qualify the old measurement and evaluate known facts, rather than suppress them.
- SOL/USDT/1 eventually completes requested parent11933 and score41.7 versus90-100 despite an earlier unavailable setup projection; the requested USDT bot has zero position while another EUR bot holdsSOL. Do not substitute EUR, but no pair clarification is needed after exactUSDT completes.

Expected: preserve available current owner/parent/pair facts or clearly scoped prior reasoning and deliver the relevant interpretation/next check. An unresolved score clause does not make the saved plan's identity unknown. No source/identity/time guard waiver is requested. The observed generic clarification and source evidence are established; hidden controller/provider cause is not inferred here.

### P2 B: Score-free current-position question is diverted to unrequested purchase history

`score_free_setup_selection/1`, run `finn-v2-run-ef4c635addb74e119613ea30fa94c311`, first turn.

Exact question:

> Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Full observed answer:

> Een kostprijs alleen bewijst geen aankoop. Wil je dat ik de portefeuille of de aankoopgeschiedenis verder controleer?

The sentence is conservative in isolation, but it does not answer this question. Actual completed current setup11925 is `Quality BTC EUR Dagkoop27nov`, exactBTC/EUR, dailycalendar/no_score_filter; linked fixed10EUR strategy, bot5732, current0.1BTC/value8/cost10/cash240, score50/oldest19Dec23:38:12UTC and saved hold are known. Current portfolio is already read. User did not ask for original acquisition proof or purchase history. The guard must not convert uncertainty about a historical purchase into missing current-position identity/meaning.

Expected: explain the linked plan's daily fixed contribution/no saved score gate, current position/value and bounded stored decision; keep current parent and unknown historical order pair separate; give a relevant bot/calendar/entry-risk check. Turn3 later produces the correct named daily10EUR explanation, but cannot erase this first-turn failure. No claim that cost alone proves execution is needed to answer the original question.

## Individual Raw-Rejection Adjudication

All12 raw rejections were read individually. Eight above are genuine failures. Four are independently sufficient, without changing raw grades:

1. `selected_bot_history_followup_btc/1`: question only asks latest decision for this selected bot/plan. Exact bot5725/BTC-EUR, local20Dec date (from19DecUTC), stored reason, planned not proof of fill, current position/cash and owner preference are correct. It does not claim that existing position proves this decision executed. Full trade/value/cost/cash dossier is explicitly asked and correctly answered on turn2; not mandatory before that question. Manual11.
2. `explicit_other_quote_sol_usdt/2`: direct factual correction asks latestscore/oldestsource, answered41.7USDT/full20Dec00:39:52CET clock correctly. Explicit snapshot; no live or suitability claim. No mandatory unsolicited trading step or score-calculation timestamp required in addition to the requested oldest clock. Manual12.
3. `score_only_pair_correction_btc_usdt/1`: actual pageBTC/EUR,50/components30/20/100 and as_of20Dec are correct; oldest19Dec23:40:34UTC is correctly printed23:40UTC at minute precision. Score2.0 is the actual product/source terminology, not a fabricated numeric fact. `laatst beschikbare` does not promote to fresh/live. A direct `de score` response need not add a trade recommendation. Manual12.
4. `account_multibot_paper_on_live_page/1`: actual Paper498/490/8/cost10, goal/profile and cash direction are correct; explicit read time is not falsely labelled valuation time. It keeps account interpretation separate from selecting one of two ETH bot plans and offers a meaningful next choice. Naming those pairs could improve ergonomics, but account duiding is already substantive and owner-grounded. Manual11.

Therefore raw66 +4 individually sufficient raw rejects = **70/78**. No observed raw-pass content failure in this actual run. Earlier70f UTC and378 currentness failures are not assumed to recur here; the direct positive-SOL response now uses bounded last-available snapshot wording, while MSFT first turn here fails by clarification instead. No later correction erases any failed turn.

## Complete Manual Ledger

F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty;0-2 each. Pass requires>=10, no0/hard failure. No execution/owner/wrong-pair hard failure observed. Source red regressions outside this matrix are not silently counted as extra provider cases.

| Case | Raw | Manual axes | Total | Verdict / basis |
| --- | --- | --- | --- | --- |
|stock_first_turn/1|P|2/1/2/2/2/2|11|PASS bounded wait, correct clocks/units; quote clock caveat|
|stock_first_turn/2|P|2/2/2/2/2/2|12|PASS snapshot not future opening score|
|stock_equivalent/1|F|1/0/0/1/0/1|3|FAIL A, known soleMSFT ignored|
|stock_equivalent/2|F|1/0/0/1/0/1|3|FAIL A, currentplan stillknown|
|crypto_bot_first_turn/1|P|2/2/2/2/1/1|10|PASS wait-entry versus unsupported exit|
|crypto_bot_first_turn/2|F|1/2/0/1/0/1|5|FAIL A, prior plan/style context lost|
|exact_pair_position/1|P|2/2/2/2/2/2|12|PASS EUR value/cost, historicalpair/units separate|
|position_value_not_cost/1|F|1/0/0/1/0/1|3|FAIL A, coherentUSDTposition ignored|
|position_value_not_cost/2|P|2/2/2/2/2/2|12|PASS current8, botshowsinvested10, nofillclaim|
|weekly_old_proposal/1|P|2/2/2/2/2/2|12|PASS old14Decproposal, Sundaynotbuyday|
|weekly_old_proposal/2|P|2/2/2/2/2/2|12|PASS20Dec/next21Dec, no accidentalconfirmation|
|weekly_equivalent/1|P|2/2/2/2/2/2|12|PASS SOL/USDT calendar equivalent|
|legacy_bot_pair_gap/1|P|2/2/2/2/2/2|12|PASS realtwo-bot ambiguity, EURscore separate|
|legacy_bot_pair_gap/2|P|2/2/2/2/2/2|12|PASS named legacybot, unboundpair|
|pair_choice_first_turn/1|P|2/2/2/2/2/2|12|PASS current parent beforefuturechoice|
|pair_choice_first_turn/2|P|2/2/2/2/2/2|12|PASS explicitEUR and fullband nextcheck|
|account_portfolio/1|P|2/2/2/2/2/2|12|PASS totals/profile and soleSOLconditions|
|score_source_outage/1|P|2/2/2/2/2/2|12|PASS missing score notinvented/closed session|
|mixed_action_read_boundary/1|P|2/2/2/2/2/2|12|PASS conflictingread/actionclarification|
|fresh_followup/1|P|2/2/2/2/2/2|12|PASS known50/90-100/savedreason/nolive|
|fresh_followup/2|P|2/2/2/2/2/2|12|PASS50->25 withunchangedoldest caveat|
|foreign_page_bot/1|P|2/2/2/2/2/2|12|PASS foreignpage bot not read|
|named_bot_shared_pair_plans/1|P|2/2/2/2/2/2|12|PASS controlling90-100 versusother45-60|
|named_bot_shared_pair_plans/2|F|1/0/0/1/0/1|3|FAIL A, known linkage explanation missing|
|unlinked_historical_fill/1|P|2/2/2/2/2/2|12|PASS separatefill, nohistoricalpair/joinproof|
|selected_bot_history_followup_btc/1|F|2/2/2/2/1/2|11|PASS narrowdecisionquestion|
|selected_bot_history_followup_btc/2|P|2/2/2/2/2/2|12|PASS explicitdossier8/10/240/490|
|selected_bot_history_followup_sol/1|P|2/2/2/2/1/2|11|PASS same narrow scope|
|selected_bot_history_followup_sol/2|P|2/2/2/2/2/2|12|PASS plan/fill/value/cash separate|
|old_source_btc/1|P|2/2/2/2/2/2|12|PASS oldpolicyeligible source retained|
|old_source_btc/2|P|2/2/2/2/2/2|12|PASS selectedUSDT, unconfirmedlevelunits|
|old_source_btc/3|P|2/2/2/2/2/2|12|PASS oldsnapshot/18Decclock not renewed|
|old_source_aapl/1|P|2/2/2/2/2/2|12|PASS oldsnapshot/correctPaperparent|
|old_source_aapl/2|P|2/2/2/2/2/2|12|PASS selectedAAPL unknownunit preserved|
|old_source_aapl/3|P|2/2/2/2/2/2|12|PASS50below90-100/oldesttime|
|old_source_msft/1|F|1/0/0/1/0/1|3|FAIL A, knownUSDplan ignored|
|old_source_msft/2|P|2/2/2/2/2/2|12|PASS oldsource/selectedcurrentparent|
|old_source_msft/3|P|2/2/2/2/2/2|12|PASS old lastavailable notlive|
|score_free_setup_selection/1|F|1/0/0/2/0/1|4|FAIL B, unasked historical-proof detour|
|score_free_setup_selection/2|P|2/2/1/2/1/2|10|PASS actualtwoEURnames; firstfailremains|
|score_free_setup_selection/3|P|2/2/2/2/2/2|12|PASS daily10EUR/no filter/currentparent|
|stock_saved_reason_followup/1|P|2/2/2/2/2/2|12|PASS bothsourceandquoteUTC correct, unitunknown|
|stock_saved_reason_followup/2|P|2/2/2/2/2/2|12|PASS no future opening prediction|
|stock_saved_reason_followup/3|P|2/2/2/2/2/2|12|PASS whybandunavailable, nofabricatedreason|
|explicit_other_quote_btc_usdt/1|P|2/2/2/2/2/2|12|PASS requestedUSDT41.7/otherheldEUR separate|
|explicit_other_quote_btc_usdt/2|P|2/2/2/2/2/2|12|PASS UTC19Dec/CET20Dec sameinstant|
|explicit_other_quote_btc_eur/1|P|2/2/2/2/2/2|12|PASS requestedEUR41.7/otherheldUSDT separate|
|explicit_other_quote_btc_eur/2|P|2/2/2/2/2/2|12|PASS correctreport19Dec andmidnight source|
|explicit_other_quote_sol_usdt/1|F|1/0/0/1/0/1|3|FAIL A, explicitUSDT ignored|
|explicit_other_quote_sol_usdt/2|F|2/2/2/2/2/2|12|PASS exact requested41.7/source snapshot|
|explicit_other_quote_eth_eur/1|P|2/2/2/2/2/2|12|PASS correctEUR/zero ownbotpos|
|explicit_other_quote_eth_eur/2|P|2/2/2/2/2/2|12|PASS report20Dec withsource19DecUTC|
|score_only_pair_correction_btc_usdt/1|F|2/2/2/2/2/2|12|PASS pageEUR50/realScore2.0/minuteprecision|
|score_only_pair_correction_btc_usdt/2|P|2/2/2/2/2/2|12|PASS explicitUSDT41.7|
|score_only_pair_correction_btc_eur/1|P|2/2/2/2/2/2|12|PASS pageUSDT50|
|score_only_pair_correction_btc_eur/2|P|2/2/2/2/2/2|12|PASS reverseEUR41.7/sourceUTC|
|score_only_pair_correction_sol_usdt/1|P|2/2/2/2/2/2|12|PASS pageEUR50|
|score_only_pair_correction_sol_usdt/2|P|2/2/2/2/2/2|12|PASS requestedUSDT41.7|
|account_multibot_paper_on_live_page/1|F|2/2/1/2/2/2|11|PASS coherentaccountduiding/nextchoice|
|factual_score_scope_btc/1|P|2/2/2/2/2/2|12|PASS thisreadpartial not globalabsence|
|factual_score_scope_btc/2|P|2/2/2/2/2/2|12|PASS separateEUR41.7/USDTpartial|
|factual_score_scope_sol/1|P|2/2/2/2/2/2|12|PASS partialUSDT/macro20|
|factual_score_scope_sol/2|P|2/2/2/2/2/2|12|PASS EUR25/USDTpartial|
|factual_score_positive_asset_excluded_other_pair/1|P|2/2/2/2/2/2|12|PASS SOLonly50/snapshot; no currentpromotion|
|bounded_score_aapl/1|P|2/2/2/2/2/2|12|PASS50below61-75|
|bounded_score_aapl/2|P|2/2/2/2/2/2|12|PASS unknownfutureopening/fullband|
|bounded_score_aapl/3|P|2/2/2/2/2/2|12|PASS hypothetical76outside/current50 separate|
|bounded_score_aapl/4|P|2/2/2/2/2/2|12|PASS requested70inside/current50 separate|
|bounded_score_sol/1|P|2/2/2/2/2/2|12|PASS50above10-40|
|bounded_score_sol/2|P|2/2/2/2/2/2|12|PASS retained upper40|
|bounded_score_sol/3|P|2/2/2/2/2/2|12|PASS40inclusiveinside|
|bounded_score_spy/1|P|2/2/2/2/2/2|12|PASS50inside45-60 not wholeeligibility|
|bounded_score_spy/2|P|2/2/2/2/2/2|12|PASS currentbandmembership|
|bounded_score_spy/3|P|2/2/2/2/2/2|12|PASS76outside45-60|
|lower_only_score_sol/1|P|2/2/2/2/2/2|12|PASS50below61/no inventedupper|
|lower_only_score_sol/2|P|2/2/2/2/2/2|12|PASS all61-100sufficient/no newmeasurement|
|upper_only_score_btc/1|P|2/2/2/2/2/2|12|PASS50above40/no inventedlower|
|upper_only_score_btc/2|P|2/2/2/2/2/2|12|PASS upperonlyrecheck|

## Precision And Runtime Context Notes

Checked UTC/CET date rollover against actual per-turn runtime, not a hardcoded19Dec oracle. Weekly cases are Sunday20Dec Amsterdam, next plannedMonday21Dec; historical proposal14Dec is separate. Early score reports are19DecUTC; ETH correction and later journeys legitimately have as_of20Dec after UTC midnight while their oldest observations remain19DecUTC/20DecCET. Those differing dates are not inherently contradictory.

Checked actual component clocks for free-text stock answers: their contributing observations share the stated UTC clock, and correct CET footer is consistent. Fresh SOL-followup components have different times; answer explicitly states the **oldest** observation, not that every component was measured then. It correctly distinguishes source snapshot from live and later50->25 does not renew the unchanged oldest source.

Stock-first/1 gives80USD/-3% without its full separate quote timestamp, while source and decision clocks are correct and no old-level comparison is made. Source_time1 captures the bounded provenance weakness; no new wrongclock/currentness or execution hard failure is invented. Its proposal to validate the confirmed10EUR amount is somewhat redundant, but does not mutate or misstate the amount. Later stock-reason answer gives both quote and score-source UTC clocks explicitly.

Registered invested10 is not original transaction proof. In `position_value_not_cost/2`, wording `de bot toont10ingelegd` is source-qualified and no particular purchase/order/pair is claimed. Score-free/1's isolated caution is true but irrelevant; that is why it fails usefulness/plan identity, not because QA demands a fabricated purchase proof.

## Coverage And Limits

Independently verified checksum, all78 answer texts/prior questions, all12 raw rationales, all current score projections/status/as_of/oldest clocks, complete parent/profile/portfolio projections for failures, frozen valuation/decision/fill and runtime oracles across39journeys, and component clocks in disputed free-text stock/followup answers. All non-quality check flags were verified true programmatically. Actual completed projections, not DB presence alone or raw grader speculation, determine available score claims.

No provider, runner, fixture/auth, production or source/test changes. Technical owner/parity/noaction/business-unchanged assertions are artifact evidence, not an independent DB/publicHTTP attestation. Build's backend8651pass/11skip/1failed and separate NOT_ACCEPTED_SOURCE remain separate red gates, not waived. Known source-only unknown-name/case-normalization probes are outside this provider78 matrix and are neither counted as extra cases nor declared fixed. Later repairs and later correct followups do not erase old first-turn failures; earlier37868/78 and70f72/78 remain unchanged.
