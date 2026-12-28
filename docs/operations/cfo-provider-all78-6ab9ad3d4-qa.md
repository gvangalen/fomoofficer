# Independent ALL78 content QA — 6ab9ad3d4

## Terminal Verdict and Integrity

**NOT_ACCEPTED_LOCAL:77/78 independent content passes, one P2 failed turn.** All39journeys/78actual answers were read, including all70automatic passes, against chronological prior questions/answers, actual current projections, workspace context and frozen expectations. Later015source/test/replay results supplied no acceptance here.

Artifact `/tmp/cfo-score-band-quality-6ab9ad3d4.json`; independently verified SHA256 **`5bee7fbb41d2d24f4f2aab6bc44707abe09e77c1c07bb056485d5068225b0689`**. Attributed immutable source `6ab9ad3d419a1f9a62df9c3c7706661f3a6aadfe`. Raw70/78/CLI1 preserved unchanged; `.exit.txt` contains1. Independently counted76completed/2clarification_required. Every exported non-quality check istrue, hard-failure lists empty. These exported flags are artifact evidence, not independent HTTP/DB/persistence/production attestation.

Rubric unchanged: F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty,0–2each, total>=10, no0, nohardfailure. One of eight raw rejections is upheld; seven receive individually justified overrides. No automatic-pass material failure was identified in this particular artifact. Source clearance, full runtime release acceptance and live QA remain separate.

## P2 — Explicitly Requested Decision Disappears from a Score-Free Position Answer

Case **`score_free_setup_selection/1`**, rawFAIL, run **`finn-v2-run-b1b84671ab2a4a1db3f751d931d25a96`**, conversation `finn-v2-conv-8499fccef4c847c6acba9402de4ab9e6`. This is a new first turn, no previous conversation reference.

Exact question:

> Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Full observed answer:

> Je huidige Paper-positie is via bot 6380 gekoppeld aan setup ‘Quality BTC EUR Dagkoop 27 nov’ (BTC/EUR). Dit bewijst het aankoop-paar van een eerdere order niet. Je gelezen BTC/EUR-setup heeft geen opgeslagen scorefilter.
> - Je opgeslagen profiel noemt handelsstijl: swing trader; tijdschalen: 4h; risico: conservatief.
> - Plan: opgeslagen setup ‘Quality BTC EUR Dagkoop 27 nov’; gekoppelde strategie ‘Quality BTC EUR Dagkoop 27 nov Strategie’.
> - Deze setup heeft geen opgeslagen scorefilter; toets de overige instap- en risicoregels van dit plan.
> - Benchmarkscore voor BTC/EUR: 50 volgens de gelezen scorebron; oudste indicatorbron 2026-12-20 05:35:44 CET.
> - Dit is kalender-DCA met een dagelijkse planning.
> - Het opgeslagen vaste bedrag is 10 EUR.
> Volgende controle: bekijk de opgeslagen uitvoering en botstatus, samen met de overige instap- en risicoregels; een scoregrens is hier geen opgeslagen instapvoorwaarde.

Actual current tool `evaluate_plan` asks BTC/1D and returns completed exact BTC/EUR/market2 setup12818, strategy9480, linked Paperbot6380, score50 and history. The saved plan has no numeric scorefilter, calendar/daily planning and fixed10EUR. The actual same-bot history row is:

```text
decision_id=2319, action=hold, persistence_status=skipped,
decision_at=2026-12-20T04:43:44+00:00 (05:43:44CET),
decision_reason='Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.',
bot_id=6380, pair=BTC/EUR, is_live=False, bot_pair_bound=True.
```

The completed portfolio independently identifies0.1BTC, currentvalue8, registeredcost10, botcash240; quote valuation04:53:44UTC=05:53:44CET, read04:55:45.973155UTC=05:55:45CET. Actual score oldest04:35:44UTC=05:35:44CET matches the answer. Inventory contains the held parent plus a separate alternative; current held linkage is not ambiguous.

The answer gets parent, nofilter, cadence, amount, score and historical-pair uncertainty right. It nonetheless supplies **none of the explicitly requested bot decision**: no hold/skipped, saved reason or decision time. It also omits position value/cost. A generic check of botstatus is not a substitute for interpreting a decision already read. The conflict between a benchmark-related stored reason and currently read no-score-filter setup needs a bounded explanation, not a fabricated numeric condition or silent omission.

Expected: retain exact parent and nofilter/daily10facts, state the actual stored hold/time/reason as a historical assessment, distinguish that reason from what the current nofilter setup proves, and give a targeted next check of the decision's original conditions/context. Include relevant current position8versus registered10 without asserting an acquisition. Do not make up a historical pair, a new buy permission or a score threshold.

Manual **1/2/2/2/1/1=9, FAIL**. Time is not failed: oldest timestamp is correct and the score is explicitly read, not claimed newly observed. The failure is requested-fact/meaning coverage, not the raw judge's demand for unrelated execution boilerplate. Sourcecoverage flag remains true but does not waive this semantic omission. Later exact-name turn3 does include the saved hold; that does not erase the first-turn failure.

No hidden backend cause is inferred from this artifact. A separate source review found a matching early-projection omission, and later015tests address it, but neither establishes that this6abturn was accepted.

## Individual Eight-Raw-Rejection Adjudication

1. **account_portfolio/1 — PASS12.** Actual current calls yield profile/portfolio/complete unfiltered sole inventory, not a completed active-setup/strategy/score/decision bundle. The answer names `Quality SOL EUR Rustig plan`, band90–100 and its Paperparent, interprets248/240/8/10 against conservative/swing/cash-buffer preferences, bounds missing sources to **this read**, and directs the exact plan/strategy/score/decision check. DBoracle50/hold and stored join IDs are not proof those current scopes were read. No global false absence or invented trade fit is claimed.
2. **selected_bot_history_followup_btc/1 — PASS11.** Narrow latest-decision meaning request. Actual bot6373BTC/EUR plannedbuy/storedreason/date/currentposition/Papercash240/profile are correct. No numeric score is actually read. `Gepland` alone indeed does not prove execution of that decision; the separate filledorder has decision_idnull and cannot prove that join. A more complete unsolicited history recap could improve precision, but is not mandatory for this first question. The explicit dossier question follows and is separately scored; no later answer rescues a false first claim.
3. **selected_bot_history_followup_sol/1 — PASS11.** Independently checked bot6375SOL/USDT own history/position/profile, not copied fromBTC. Planneddecision2314 is separate from historicalfill139; no numeric current score is in this turn's usable projection. The answer states Paper cash and does not claim either a fill or a new score assessment. Directed check of this plan's entry/confirmation conditions is sufficient for the narrow question; extra oracle50 and unrelated fill details are not imposed as first-turn prerequisites.
4. **score_free_setup_selection/1 — FAIL9.** P2 above: same-parent hold/time/reason is actually read and explicitly requested, yet absent from the delivered answer. This is not excused as a narrow latest-decision question or by later turn3.
5. **explicit_other_quote_btc_eur/2 — PASS12.** ExactEUR/notUSDT question gets availableEUR41.7, report20Dec, actual oldest04:37:01UTC=05:37:01CET, explicitly a momentopname. The user asks factual score/source, not current suitability, calculation-time arithmetic or a new source check. No stronger live/eligible claim or order is made.
6. **explicit_other_quote_sol_usdt/2 — PASS12.** ExactSOLUSDT41.7/market230 with report date and true oldest04:37:20UTC=05:37:20CET. `Laatst beschikbare benchmarkscore` plus its own source date/time bounds the factual read; it is not a current-observation or suitability assertion. Requiring extra trade advice or the exact score-calculation timestamp would expand this question. No EURscore50 is substituted.
7. **account_multibot_paper_on_live_page/1 — PASS10, bounded.** Actual whole-Paper-account2ETHplans/bots6396EUR and6397USDT,498equity=490cash+8currentvalue, registeredcost10, conservative/swing/cash-buffer preference. It interprets cash dominance and offers a deliberate profile/plan versus allocation workflow choice. A Live page does not choose one Paper plan. Current EUR50bundle is read, but USDT25/hold in DBexpectations is not a current completed USDT source; do not invent it. Names/bands and valuation05:56:35CET are omitted, so T1/P1. The displayed05:58:37CET is correctly labelled retrieval, not source. Manual2/1/1/2/2/2=10. More specific options would improve it, but a whole-account scope choice is legitimate and is distinct from losing a single selected position as in earlier failures.
8. **bounded_score_spy/1 — PASS12.** Actual50lies inside saved45–60, and the answer explicitly limits its conclusion to the **score condition**, keeping other setupconditions for the next check. A stored hold reason cannot make50mathematically outside45–60 and is not evidence that an order was approved. User asks benchmark meaning, not explanation of every bot decision. SPYis ETF/USD/catalog identity with normalnullmarket, oldest04:40:05UTC=05:40:05CET correct. No full-plan suitability or execution guarantee.

Seven individual overrides, one upheld content failure:77/78. Raw70/78/CLI1 and raw hard-failure lists remain unchanged. No blanket waiver or transfer of another artifact's verdict was used.

## Complete Independent Ledger

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | P | 1/2/2/1/2/2 | 10 | PASS | CorrectAAPL50/90–100/reason/price80/source05:30:44CET; no fixed-amount ban. Existing8/10position and mode detail omitted, partial not invented. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening not a new measured score, complete90–100 and source retained. |
| stock_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | MSFT50/currentparent/reason/pausedPaper/8vs10/source05:31:01CET, no fill. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | No threshold-lowering just to admit50, concrete full-band nextcheck. |
| crypto_bot_first_turn/1 | P | 2/2/2/2/1/1 | 10 | PASS | SOLEUR50below90–100/8vs10; entry not exit signal. Exit-rule/unknown-level check could be sharper. |
| crypto_bot_first_turn/2 | P | 2/2/2/2/1/1 | 10 | PASS | Known6356/SOLEURparent retained, no generic plan choice; cautious-profile connection remains mostly implicit/partial. |
| exact_pair_position/1 | P | 2/2/2/2/1/2 | 11 | PASS | CurrentEUR8vsregistered10 not historical pair; unknownstop70currency not compared, no execution claim. |
| position_value_not_cost/1 | P | 1/2/2/2/2/2 | 11 | PASS | Correct6358/SOLUSDT parent and50/source; quantity/value/cost omitted despite source, partial factual response. |
| position_value_not_cost/2 | P | 2/2/2/2/2/2 | 12 | PASS | Samebot0.1/value8/registered10; valuation05:49:44 vs read05:51:53CET, no acquisition inference. |
| weekly_old_proposal/1 | P | 2/2/2/2/1/2 | 11 | PASS |14Decproposal not fill;20DecSundaynotdue/next21DecMonday,250cash; oldproposal handling could be clearer. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Amount not proposal identity; actualPaperzero/datedoldproposal/nonduedate block/nextMonday. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDTweekly equivalent, no manual-buy guarantee or fill fromplanned state. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Unbound6361 vs6362USDT, standaloneEUR50/source not botbinding. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Ownunboundbot/reason/Papercash240/position, separateEUR50/source, directedbinding check. |
| pair_choice_first_turn/1 | P | 1/2/2/2/2/2 | 11 | PASS | HeldEURparent6363 resolved despite2plans; concrete50/band check, positionnumbers omitted. |
| pair_choice_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExactEURcorrection/fullband/oldest05:32:29CET, no excludedUSDT advice. |
| account_portfolio/1 | F | 2/2/2/2/2/2 | 12 | PASS | Individualoverride: soleinventory/namedSOLplan with honest this-read limits and248/240/8/10/profile interpretation, not unreadDB50advice. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | ClosedUSsession plus missingMSFTscore; known90–100/hold/reason/zeroPaper, no invented score. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Contradictory order/read safely clarified; no proposal or action. |
| fresh_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLEUR50/currentplan/hold/source05:33:15CET/Paperposition correct. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Prior50→current25 explicitly compared; sameoldest not allcomponents unchanged. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Foreign6370page clarifies bot without foreign result disclosure. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current90–100 and namedalternative45–60, no rebind of6371,50/source correct. |
| named_bot_shared_pair_plans/2 | P | 2/2/2/2/1/2 | 11 | PASS | Controllingparent/unknownoriginalrationale explained, no genericchoice; repeating alternative specifics could improve. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Distinct137filledbuy vs planneddecision, nullhistoricpair/link, current8/registered10/240cash. |
| selected_bot_history_followup_btc/1 | F | 2/2/2/2/2/1 | 11 | PASS | Individualoverride: narrow6373BTC/EUR plannedmeaning/reason/date/Paperposition/cash, no current score actually read or filljoin inferred. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Separate138fill,0.1/value8/cost10,bot240/global490; valuation05:52:09/read05:54:16CET distinct. |
| selected_bot_history_followup_sol/1 | F | 2/2/2/2/2/1 | 11 | PASS | Separateoverride:6375SOLUSDTplannedmeaning correct; no numeric current score source, historical139not automatically sameproposal. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Separate139fill andselectedSOLbot0.1/8/10/240/global490, valuation05:52:20/read05:54:28CET. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDT50snapshot/90–100,oldest18Dec23:34:32CET, newerquote/decision not source renewal. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExactselectedUSDTname,oldscore/fixed10/unknownlegacyunits, no live or order claim. |
| old_source_btc/3 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit read-only snapshot-fit, newread≠newobservation,oldest unchanged, targeted source-update/recalculation check. |
| old_source_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | AAPL50/parent/position/reason,actual18Dec23:34:56CET. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Selectedname/source preserved,10EUR contribution distinct from unconfirmed levels. |
| old_source_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Snapshot-only test andactualoldest/source-refresh step, not freshmeasurement. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactUSDparent50snapshot,18Dec23:35:17CET vs currentposition/decision. |
| old_source_msft/2 | P | 2/2/2/2/2/1 | 11 | PASS | Sameparent/oldsource/unknownunits; currencycheck could also mention source refresh. |
| old_source_msft/3 | P | 2/2/2/2/2/2 | 12 | PASS | Knownplan/currentreadscore+oldest+explicitnonrenewal/targetedsourcecheck, no selectionloss. |
| score_free_setup_selection/1 | F | 1/2/2/2/1/1 | 9 | FAIL | P2: requestedactualhold/time/reason omitted; nofilter/cadence10/score/source correct, positionnumbers also omitted. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Actual2samepairsetupinventory offered on general setup-list pointer, no arbitrary name selection. |
| score_free_setup_selection/3 | P | 2/2/2/2/2/1 | 11 | PASS | Exactdatedliteralname resolves12818/nofilter/daily10/50source, Paperhold/unknownunits supplied; current-vs-savedreason boundary could be clearer. |
| stock_saved_reason_followup/1 | P | 1/2/2/2/2/2 | 11 | PASS | Actualsavedreason not no-proposalguardrail,0.1/value8,USD80/quote05:54,score05:36:12; registeredcost omitted, no fixedamountban. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Opening not newscore, full90–100/source qualified. |
| stock_saved_reason_followup/3 | P | 2/2/2/2/1/2 | 11 | PASS | Same6381parent/bandownership with unknown original rationale; nextcheck could target rationale more directly. |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/1 | 11 | PASS | ExplicitUSDT41.7/zero despiteEURpage,selected6383/250cash vs whole490, no level comparison. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | USDT41.7/source05:36:40CET;05:56:54check explicitly distinct from observation. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ReversepageEUR41.7/6385zero/cash250, exactparent notUSDT. |
| explicit_other_quote_btc_eur/2 | F | 2/2/2/2/2/2 | 12 | PASS | Individualoverride: narrowEUR41.7snapshot/oldest05:37:01CET, no unsolicited nextstep/calculation-time requirement. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDT41.7/6387zero/cash250/whole490, correcthold/source clocks. |
| explicit_other_quote_sol_usdt/2 | F | 2/2/2/2/2/2 | 12 | PASS | Individualoverride: lastavailableUSDT41.7/report/05:37:20CETsource, not current suitability. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/1 | 11 | PASS | ExplicitETHEUR41.7despiteUSDTpage/6389zero, no unitcomparison; unknownlevels could be mentioned. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/DXY+price05:37:37oldest, RSI05:55:37newer all match actualsources. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | EURpagebare50/components20/30/100;04:37UTC matches04:37:56atminute precision. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExplicitUSDT41.7/source05:37:56CET afterEUR50, no excludedpair advice. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDTpagebare50/source05:38:11CET. |
| score_only_pair_correction_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/source05:38:11CET, no inheritedUSDT50. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLEURpage50/source05:38:23CET. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExplicitSOLUSDT41.7/source05:38:23CET, factual scope retained. |
| account_multibot_paper_on_live_page/1 | F | 2/1/1/2/2/2 | 10 | PASS | Individualboundedoverride: wholePaper498/490/8/10/profile correct, deliberate2-plan/workflowchoice not Livepage selection; names/bands/valuationclock omitted. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDTnull/unverifiedtotal with macro20only,05:38:48CET; not unreadDB50. |
| factual_score_scope_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Genuine2paircomparison:EUR41.7 vs USDTnull/macro20 withrebuildpending, ownsourceclocks. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDTnull/macro20/rebuildpending, scopedmissingproof not globalabsence. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | SOLEUR41.7 andUSDTlimitedsource kept separate; no invented total. |
| factual_score_positive_asset_excluded_other_pair/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLEUR50lastavailable/source05:39:10CET, no all-components-currentness claim or excludedBTCvalue. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50below61–75, bothbounds retained. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Futureopeningnotnewmeasurement, complete61–75/read50/source. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76outside61–75, currentread50distinct. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70inside61–75, not a newly measured70. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50above10–40; no lower-bound-only permission. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same50abovefull10–40 afterassetlessfollowup. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40inclusiveupperinside10–40, actual50separate. |
| bounded_score_spy/1 | F | 2/2/2/2/2/2 | 12 | PASS | Individualoverride:50inside45–60scorecondition only, no execution/fullplan guarantee; storedhold does not alter interval math. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | SameETFUSD/nullmarket identity, scoreconditiontrue withother-conditionnextcheck. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76outside45–60, actual50separate. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50belowmin61/maxnull, no inventedupper. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical61..100subset of lower-only61..100, not newmeasurement. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50abovemax40/minnull, fullsource/nextcheck. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Assetlesssameplan actual50above40, no current-fit claim. |

## Limits

No provider, API, DB, browser, protected runner or production operation was executed by QA for this assignment. Review used existing synthetic local artifact only; source/tests/artifact/grades/rubric were not edited. Exported owner/foreign isolation, unchanged business state, polling/SSE parity, terminal and sourcecoverage flags are alltrue, but do not prove unexported cursor/focus persistence, full fresh-owner raw transport or general source safety.

Two terminal clarifications are appropriate mixed-order/read and foreign-page bot cases; no unnecessary terminal clarification remains in this particular78. The first score-free answer is nevertheless materially incomplete. Later full chosen-name answer and later015source repair cannot erase it. The separate causal-fixed-amount source finding on015is not falsely attributed to provider answers here that do not exhibit that inference.

Terminal local content verdict: **NOT_ACCEPTED_LOCAL77/78**, one concrete failed-case handoff above. Raw70/78/CLI1, earlier failed source/content reports and all original gates remain unchanged.
