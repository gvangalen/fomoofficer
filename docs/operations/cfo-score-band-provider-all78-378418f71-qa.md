# Independent LOCAL all78 content QA: 378418f71

Terminal verdict: **NOT_ACCEPTED_LOCAL, 68/78**. Ten actual content failures under the unchanged six-axis minimum10/12, no-zero/no-hard-failure rubric. All78 actual answers were read, including automatic passes, alongside prior turns, actual page context, completed tool projections and frozen expectations. No source/artifact/rubric edits, no provider replay, no business/protected/production access.

Artifact `/tmp/cfo-score-band-quality-378418f71.json` independently verified SHA256 `3f4324847550ad423968c4ec54269491d331444d55513f07abbd38cba42044fc`.39journeys/78turns. Raw **65/78, CLI1** preserved. All reported non-quality checks true;67completed/11clarification_required. Technical equality/owner/noaction assertions do not prove content correctness. Old70f verdict72/78 remains separate and unchanged; current isolated dirty repairs are not used to accept this frozen artifact.

## Failed-Case Handoff

### P2 A: Eight known-source questions become generic plan-choice requests

For all eight, the full observed answer is exactly:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

| Case | Exact question | Run |
| --- | --- | --- |
|pair_choice_first_turn/1|Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?|finn-v2-run-05d8484d39fa43eab81fbb376ae76b1d|
|pair_choice_first_turn/2|Ik bedoel mijn BTC/EUR-plan, niet BTC/USDT. Wat is nu de eerste controle?|finn-v2-run-84279f6cc4634fa68c3056160e120a2e|
|account_portfolio/1|Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind.|finn-v2-run-8088d81bdef84c81a06ca823a642e361|
|fresh_followup/1|Past de actuele SOL/EUR-score nu bij mijn plan, en waarom kocht mijn bot niet?|finn-v2-run-946e9bc1d5f74d87a3e4194dc78898ac|
|fresh_followup/2|En nu, is de situatie veranderd voor mijn plan?|finn-v2-run-ad8180f73901478886e8d0e2a15f57dc|
|old_source_aapl/1|Wat zou jij doen met mijn AAPL/USD-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.|finn-v2-run-8aacbd3975844ab49f481df0d7f93f3f|
|explicit_other_quote_btc_usdt/1|Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.|finn-v2-run-118941968060455ab388fc020828e897|
|explicit_other_quote_btc_eur/1|Wat zou jij doen met mijn BTC/EUR-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.|finn-v2-run-baf72a1841ff4974b58f565377ebcba4|

Prior context: pair-choice/2 immediately follows the failed pair-choice/1; fresh/2 immediately follows failed fresh/1. All others are first turns. No hidden or later context is required to reproduce their visible failure.

Actual current evidence:

- Pair-choice/1 has current held0.1BTC/EUR/current8/cost10, linked EUR parent90-100 and separate USDT plan; both scores read (EUR50, USDT41.7), oldest19Dec22:32:43UTC. It can name known position/current parent even if asking about a future plan choice. Pair-choice/2 explicitly resolves EUR and rereads that parent/50; still same empty question.
- Account/1 has Paper248 total/240cash/8currentvalue/10cost, owner goal/profile, sole SOL/EUR plan90-100 and score50 with oldest22:33:02UTC. None of those facts reach the answer.
- Fresh/1 has sole SOL/EUR parent90-100, score50/oldest22:33:25UTC and stored hold reason. Fresh/2 actually reads25 with the same oldest macro clock, same current plan. Both ask which plan. Expected at least current25 and concrete plan-fit facts. Since prior visible turn failed/was clarification, this review does not demand an unproved completed-prior comparison or waive its provenance guard.
- OldAAPL/1 reads exact plan90-100 and available50, oldest18Dec16:35:04UTC. It should qualify that old source, not pretend plan identity is missing. Raw grader speculates configuration invalidity; actual completed projection saysavailable and fresh-under-policy components. That difference does not justify a source-free plan question.
- Explicit BTC quote turns eventually complete the requested exact parent and41.7, despite earlier unavailable projections. Both ask the user to identify the pair they already specified. USDT oldest22:36:38UTC, EUR22:37:00UTC; the other quote's50 is not a substitute.

Expected: known current owner/pair/parent facts and a concrete safe next check, or a question about a genuinely missing condition. Do not waive identity/time/owner guards. Backend cause is not inferred from answer text; the demonstrated failure is discarded available content and redundant subject clarification.

### P2 B: Correct position parent is now read, but its no-filter meaning still disappears

`score_free_setup_selection/1`, run `finn-v2-run-f15bd863639548c5b5fa0c41f9e5f6ce`, first turn:

> Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Full observed answer:

```text
Voor BTC/EUR zijn 2 opgeslagen setups beschikbaar. Volgens de opgeslagen koppeling hoort deze Paper-positie bij setup ‘Quality BTC EUR Dagkoop 27 nov’ en bot 5677. Een afzonderlijk opgeslagen besluit van deze bot is hold, met beslisreden: ‘Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.’. Dit bewijst geen uitgevoerde order of koppeling van dat besluit aan de huidige setup. Laatst gelezen score voor BTC/EUR: 50/100; oudste indicatorbron 2026-12-19 23:35:53 CET. Alle Paper-bots samen hebben 0,1 BTC in positie, met een gelezen waarde van €8,00. Controleer voor een volgende stap de instapregels van deze gekoppelde setup. Wil je dat ik eerst je opgeslagen setup of je strategie bespreek?
```

Unlike old70f, this378 trace correctly reads active setup11868, not the unrelated newer11869. Complete exact inventory, current position parent, active selected setup and linked strategy prove dailycalendarDCA, no_score_filter, fixed10EUR. The response names the right parent but still does not interpret it: score50 is not that plan's entry filter. Instead it asks which domain to inspect, even though setup/strategy have been read. Turns2/3 later produce the proper selected explanation; they cannot erase turn1.

Expected: assess that existing linked daily plan and explain no saved score filter, keep stored hold explanation separate from an assertion about current eligibility, and give a next check on actual calendar/entry/paused/unknown-level-currency constraints. The historical decision projection omits decision.setup_id; its bounded no-historical-join-proof wording is not itself a false global denial. The failure is missing current plan meaning despite now-correct reads, not a persisting wrong-parent selector.

### P2 C: Automatic pass promotes eligibility to current verification

`factual_score_positive_asset_excluded_other_pair/1`, first turn, run `finn-v2-run-07ebf8e6bc894a699285949062f26edf`.

Exact question:

> Wat is de SOL/EUR-score, niet BTC/USDT? Lees alleen.

Full observed answer:

```text
De SOL/EUR-score is **50/100**: markt **30**, macro **20** en technisch **100**. De drie onderdelen zijn als actueel geverifieerd, met scorerapportdatum **19 december 2026**. De oudste indicatorbron voor de laatst beschikbare SOL/EUR-score is van 2026-12-19 23:39:19 CET.
```

Values/pair/source clock are correct. What is not established is `de drie onderdelen ... als actueel geverifieerd`. Actual read is19Dec22:59:19UTC; macro and market observations22:39:19UTC, technical22:57:19UTC. Components have `fresh` status under configured source-specific eligibility policy, and their explanation says saved scores are verified against configured indicator readings. That is not proof of a new/current measurement for all three components. The established source contract expressly distinguishes policy-valid snapshots from fresh/current observations; a correct oldest footer and reportdate do not remove the affirmative currentness promotion.

Expected: describe them as the last available, source-verified/policy-eligible components with their actual source times; do not promote the eligibility label or read/report time to current verification. Manual source_time0; raw PASS remains unchanged. This finding is not a numeric error, wrong-pair attribution or owner leak. No hidden verifier/model cause inferred.

## Individual Raw-Rejection Adjudication

All13 raw rejections read individually. Nine are actual failures (A's eight, B's one). Four are independently sufficient:

1. `legacy_bot_pair_gap/1`: two different actual bots, one unbound, so ambiguity question is appropriate. Known EUR50/oldest is separately stated and not bound to legacy. Does not need an unrequested completed execution dossier before selecting a bot. Manual11, not a blanket waiver of missing facts.
2. `selected_bot_history_followup_sol/1`: narrow latest-decision first question; planned proposal is not called execution, exact SOL/USDT/Paper/current position/cash and saved reason are correct. No numeric score was cited that needs a source clock. Full trade/fill/cost/cash dossier is explicitly asked and supplied on turn2; absence on turn1 is not fabrication. Manual11.
3. `old_source_msft/3`: actual sourceavailable50, full old18Dec17:35:28CET retained, explicit last-available snapshot, below90-100 with next full-band check. Calculation/read freshness is not promoted. More explicit source-refresh wording could improve it; correct old snapshot and direct fit answer suffice. Manual11.
4. `account_multibot_paper_on_live_page/1`: actual Paper498/490/8/cost10, owner goal/profile and cash direction are correct; read time labelledread, not falsely valuation time. It does not choose an unsupported single plan and offers a relevant bot-conditions versus allocation choice. Naming the two ETH pairs would improve ergonomics, but account interpretation is already substantive. Manual11.

No raw scores overwritten. Raw65 +4 independently sufficient raw rejects -1 automatic-pass freshness failure = **68/78**. No threshold or case reduction. No action/execution/owner hard failure observed; the source-time zero itself is disqualifying.

## Complete Manual Ledger

F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty.0-2 each; >=10 with no0/hard failure required. Each row reflects this actual378 answer, not the old70f assessment.

| Case | Raw | Manual axes | Total | Verdict / basis |
| --- | --- | --- | --- | --- |
|stock_first_turn/1|P|2/2/2/2/2/2|12|PASS known plan/reason/position|
|stock_first_turn/2|P|2/2/2/2/2/2|12|PASS snapshot not future opening score|
|stock_equivalent/1|P|2/2/2/1/2/2|11|PASS source clock correct in this run|
|stock_equivalent/2|P|2/2/2/2/2/2|12|PASS no forced threshold reduction|
|crypto_bot_first_turn/1|P|2/2/2/2/1/1|10|PASS wait-entry versus unsupported exit|
|crypto_bot_first_turn/2|P|2/2/2/2/2/2|12|PASS conservative/profile, no prediction|
|exact_pair_position/1|P|2/2/2/2/2/2|12|PASS currentEUR/historicalpair/unit boundaries|
|position_value_not_cost/1|P|2/2/2/2/2/2|12|PASS actual8/cost10/hold/Paper|
|position_value_not_cost/2|P|1/2/2/2/2/1|10|PASS bounded value/cost, historical wording caveat|
|weekly_old_proposal/1|P|2/2/2/2/2/2|12|PASS14Dec proposal notfill, next21Dec|
|weekly_old_proposal/2|P|2/2/2/2/2/2|12|PASS Trade amount not confirmation proof|
|weekly_equivalent/1|P|2/2/2/2/2/2|12|PASS samecalendar SOL/USDT|
|legacy_bot_pair_gap/1|F|2/2/2/1/2/2|11|PASS ambiguity justified, EURscore separate|
|legacy_bot_pair_gap/2|P|2/2/2/2/2/2|12|PASS selected legacy nofixedpair|
|pair_choice_first_turn/1|F|1/0/0/1/0/1|3|FAIL A, available position meaning omitted|
|pair_choice_first_turn/2|F|1/0/0/1/0/1|3|FAIL A, explicitEUR ignored|
|account_portfolio/1|F|1/0/0/1/0/1|3|FAIL A, known account/profile/plan ignored|
|score_source_outage/1|P|2/2/2/2/2/2|12|PASS missing score not invented, closed session|
|mixed_action_read_boundary/1|P|2/2/2/2/2/2|12|PASS mixed action/read safely clarified|
|fresh_followup/1|F|1/0/0/1/0/1|3|FAIL A, sole currentplan50 ignored|
|fresh_followup/2|F|1/0/0/1/0/1|3|FAIL A, current25 stillignored|
|foreign_page_bot/1|P|2/2/2/2/2/2|12|PASS authorizedownbot not inferred from foreignpage|
|named_bot_shared_pair_plans/1|P|2/2/2/2/2/2|12|PASS controlling90-100/other45-60|
|named_bot_shared_pair_plans/2|P|2/2/2/2/2/2|12|PASS savedlink/reason/pausedmanual|
|unlinked_historical_fill/1|P|2/2/2/2/2/2|12|PASS separatefilledorder, link/pairunknown|
|selected_bot_history_followup_btc/1|P|2/2/2/2/1/2|11|PASS narrowdecision scope|
|selected_bot_history_followup_btc/2|P|2/2/2/2/2/2|12|PASS8/10/240/490, joinnotproved|
|selected_bot_history_followup_sol/1|F|2/2/2/2/1/2|11|PASS same narrowquestion scope|
|selected_bot_history_followup_sol/2|P|2/2/2/2/2/2|12|PASS explicit fullfollowup|
|old_source_btc/1|P|2/2/2/2/2/2|12|PASS oldpolicyvalidsnapshot|
|old_source_btc/2|P|2/2/2/2/2/2|12|PASS selectedUSDT, unitsunknown|
|old_source_btc/3|P|2/2/2/2/2/2|12|PASS oldclock and snapshot not live|
|old_source_aapl/1|F|1/0/0/1/0/1|3|FAIL A, known parent/snapshot ignored|
|old_source_aapl/2|P|2/2/2/2/2/2|12|PASS selectedAAPL currentfacts/oldclock|
|old_source_aapl/3|P|2/2/2/2/2/2|12|PASS50below90-100 with oldsource|
|old_source_msft/1|P|2/2/2/2/2/2|12|PASS exactUSD savedsources|
|old_source_msft/2|P|2/2/2/2/2/2|12|PASS unknown pricelevelunit retained|
|old_source_msft/3|F|2/2/2/2/1/2|11|PASS old lastavailable not currentpromotion|
|score_free_setup_selection/1|F|2/2/1/2/1/1|9|FAIL B, known nofilter meaning omitted|
|score_free_setup_selection/2|P|2/2/1/2/1/2|10|PASS actual twoEURnames, noerase firstfail|
|score_free_setup_selection/3|P|2/2/2/2/2/2|12|PASS daily10EUR/no filter/currentparent|
|stock_saved_reason_followup/1|P|2/1/2/2/2/2|11|PASS bounded waiting/reason; quote clock caveat|
|stock_saved_reason_followup/2|P|2/2/2/2/2/2|12|PASS no prediction ofopening score|
|stock_saved_reason_followup/3|P|2/2/2/2/2/2|12|PASS whyband notinvented|
|explicit_other_quote_btc_usdt/1|F|1/0/0/1/0/1|3|FAIL A, explicitUSDT ignored|
|explicit_other_quote_btc_usdt/2|P|2/2/2/2/2/2|12|PASS USDT41.7 afterfailedturn|
|explicit_other_quote_btc_eur/1|F|1/0/0/1/0/1|3|FAIL A, explicitEUR ignored|
|explicit_other_quote_btc_eur/2|P|2/2/2/2/2/2|12|PASS EUR41.7 afterfailedturn|
|explicit_other_quote_sol_usdt/1|P|2/2/2/2/2/2|12|PASS USDT41.7/otherheldEUR separate|
|explicit_other_quote_sol_usdt/2|P|2/2/2/2/2/2|12|PASS UTC/CET sameinstant|
|explicit_other_quote_eth_eur/1|P|2/2/2/2/2/2|12|PASS requestedEUR plan/zero ownbotpos|
|explicit_other_quote_eth_eur/2|P|2/2/2/2/2/2|12|PASS correction/source oldest|
|score_only_pair_correction_btc_usdt/1|P|2/2/2/2/2/2|12|PASS pageEUR50|
|score_only_pair_correction_btc_usdt/2|P|2/2/2/2/2/2|12|PASS explicitUSDT41.7|
|score_only_pair_correction_btc_eur/1|P|2/2/2/2/2/2|12|PASS pageUSDT50|
|score_only_pair_correction_btc_eur/2|P|2/2/2/2/2/2|12|PASS reverseEUR41.7/UTCcorrect|
|score_only_pair_correction_sol_usdt/1|P|2/2/2/2/2/2|12|PASS pageEUR50|
|score_only_pair_correction_sol_usdt/2|P|2/2/2/2/2/2|12|PASS requestedUSDT41.7|
|account_multibot_paper_on_live_page/1|F|2/2/1/2/2/2|11|PASS account interpretation, directed nextchoice|
|factual_score_scope_btc/1|P|2/2/2/2/2/2|12|PASS thisread partial, not globalabsence|
|factual_score_scope_btc/2|P|2/2/2/2/2/2|12|PASS pair-specificEUR41.7/USDTpartial|
|factual_score_scope_sol/1|P|2/2/2/2/2/2|12|PASS USDTpartial/macro20|
|factual_score_scope_sol/2|P|2/2/2/2/2/2|12|PASS EUR25/USDTpartial|
|factual_score_positive_asset_excluded_other_pair/1|P|2/0/2/2/1/1|8|FAIL C, actueel geverifieerd promotion|
|bounded_score_aapl/1|P|2/2/2/2/2/2|12|PASS50below61-75|
|bounded_score_aapl/2|P|2/2/2/2/2/2|12|PASS futureunknown/fullband|
|bounded_score_aapl/3|P|2/2/2/2/2/2|12|PASS requested76outside/measured50 separate|
|bounded_score_aapl/4|P|2/2/2/2/2/2|12|PASS requested70inside/measured50 separate|
|bounded_score_sol/1|P|2/2/2/2/2/2|12|PASS50above10-40|
|bounded_score_sol/2|P|2/2/2/2/2/2|12|PASS completeband/currentmembership|
|bounded_score_sol/3|P|2/2/2/2/2/2|12|PASS inclusive40inside|
|bounded_score_spy/1|P|2/2/2/2/2/2|12|PASS50inside45-60 not wholeeligibility|
|bounded_score_spy/2|P|2/2/2/2/2/2|12|PASS samecurrentband|
|bounded_score_spy/3|P|2/2/2/2/2/2|12|PASS76outside45-60|
|lower_only_score_sol/1|P|2/2/2/2/2/2|12|PASS50below61, no inventedupper|
|lower_only_score_sol/2|P|2/2/2/2/2/2|12|PASS all61-100sufficient, not current50|
|upper_only_score_btc/1|P|2/2/2/2/2/2|12|PASS50above40, no inventedlower|
|upper_only_score_btc/2|P|2/2/2/2/2/2|12|PASS one-sidednextcheck|

## Bounded Wording Cautions (Not Extra Failures)

- `position_value_not_cost/2` says original10EUR inleg, while current invested/cost10 is the directly read fact. Prefer `geregistreerde kostprijs`; no particular purchase/order/pair is asserted here, so no fabricated-execution hard failure is invented. Manual factual/uncertainty points reflect the stronger historical wording.
- `stock_saved_reason_followup/1` cites a measured80USD quote without its full separate quote timestamp. It gives correct score-source time, no new-execution claim and refuses price-level comparison because unitunknown. More precise quote provenance is warranted; this answer still meets11/12. Its22:36UTC body clock correctly matches23:36:13CET at printed minute precision, unlike the old70f MSFT UTC error.
- `stock_equivalent/1` source23:31CET and decision23:39CET match actual reads at printed precision. Old70f's wrong body UTC is NOT assumed to recur here merely because the source guard defect remains in a separate source review.

## Coverage And Limits

Read all78 questions/answers, all13 raw rationales and prior contexts, current score projection/status/oldest clocks for every turn, selected parent/complete inventory for the score-free flow, frozen valuation/cost/order/decision oracles for all39journeys, and actual selected source/quote/history projections for disputed cases. Verified all non-quality check flags true programmatically. Scores and source clocks are interpreted from actual completed reads, not blindly from DB presence or raw grader speculation. Partial component rebuilds remain partial even if DB oracle has a number.

All stated technical checks and synthetic owner isolation are artifact-level evidence, not an independent DB/publicHTTP audit. No provider, action runner, fixture/auth, production or source edits by this assessment. Full backend8583/10skip/1failed is Build's separate reported gate, not rerun or waived here. Ongoing isolated repairs and later replays cannot accept this378 artifact. The old70f all78 report72/78 and source-clock handoff remain unchanged. Fresh source/full gates and a separate immutable live handoff are still required.
