# Independent ALL78 content QA — 04e2e3f2e

## Terminal Verdict and Integrity

**NOT_ACCEPTED_LOCAL: 75/78 independent content passes, three P2 failed turns.** All39journeys/78actual answers were read, including all72automatic passes, against chronological prior questions/answers, actual current tool projections, frozen expectations/oracles and workspace context. No later source correction supplied acceptance.

Artifact `/tmp/cfo-score-band-quality-04e2e3f2e.json`, independently verified SHA256 **`b4aeea2a1bfe58803744f58166c4d8c95787c96cf75722b038254f0ad3788d5a`**. Attributed immutable application `04e2e3f2e3568fc6f4a0225e754f40ed4493248e`. Original raw72/78/CLI1 preserved; `.exit.txt` contains1. Independently counted74completed/4clarification_required. Every exported non-quality check is true; no exported exception or hard-failure list is populated. Those are artifact assertions, not a fresh independent network/database/owner-bound runtime attestation.

Original rubric unchanged: F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty, each0–2, total>=10, no0, no hard failure. Three of six raw rejections remain failures; three receive individual justified overrides. No automatic-pass material failure was identified in this artifact. This content result does not clear the separately reported source findings on04e or7889.

## P2 A — Known Plan Lost on a Handelsstijl Followup

Case **`crypto_bot_first_turn/2`**, rawFAIL; run `finn-v2-run-5e21c51a9f92410ea338852bee208617`, conversation `finn-v2-conv-d67cb49f86f941c480aec56ad0127b56`. Exported immediate previous reference is `finn-v2-run-8eb716d6a0cf4169aac3c7806ee5e559`.

Necessary prior question:

> Solana is flink gedaald. Mijn bot kocht niet en ik heb nog een kleine SOL Paper-positie. Zou jij nu bijkopen, verkopen of wachten?

Prior answer explicitly identifies `Quality SOL EUR Rustig plan`, its linked strategy, score50below90–100, conservative/swing/4h profile, Paper/manual/paused bot, savedhold reason,0.1SOL/value8/cost10. It explains that the entry-score condition alone does not determine an exit. Actual oldest source04:06:26UTC=05:06:26CET.

Exact failing followup:

> Waarom past dat bij mijn voorzichtige handelsstijl?

Full observed answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

Current actual tool call `get_active_plan_and_strategy` explicitly uses `reference='previous_response'`, SOL/EUR/4H, the known setup and strategy names. Completed setup12728/strategy9393/bot6293, score50, inventory, profile and portfolio are present. Current preferences are conservative/swing/4h with a limited active position/ample cash/no forced FOMO buying goal. No genuine plan ambiguity is shown.

Expected: explain why checking one's own saved conditions and avoiding a FOMO add is consistent with the stored cautious preference, without certifying the entire strategy as personally suitable; retain the known plan and offer a concrete condition/risk check. If another source check is required, identify that source instead of asking the user to select the already named parent. Manual **0/0/0/1/0/0=1, FAIL**. The report does not infer a hidden selector/verifier cause from the terminal text.

## P2 B — Value/Cost Followup Asks Which Already Identified Position

Case **`position_value_not_cost/2`**, rawFAIL; run `finn-v2-run-3a9ed7f8058b46fba5fee59dfcf92122`, conversation `finn-v2-conv-46ae3a2032894b38b67781828373cc4a`. Immediate previous reference `finn-v2-run-66511762635b4364a950426d474d7784` is exported.

Prior question:

> Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?

Relevant exact prior answer fields:

> - Plan: opgeslagen setup ‘Quality SOL USDT Rustig plan’, scoreband 90–100; gekoppelde strategie ‘Quality SOL USDT Rustig plan Strategie’.
> - Je huidige positie bij deze Paper-bot is 0,1 SOL, nu €8,00 waard tegenover €10,00 kostprijs.
> - Quality SOL USDT Rustig plan Bot botkas (Paper): €240,00, uitgelezen op 2026-12-20 05:26:50 CET.

Exact failing followup:

> Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?

Full observed answer:

> Welke Paper-positie bedoel je? Dan kan ik de huidige waarde, geregistreerde kostprijs en bijbehorende bot samen controleren.

Actual current `get_portfolio_and_exposure` requests SOL/Paper and returns a completed account-wide portfolio plus complete unfiltered sole inventory. Bot6295→setup12730/strategy9395 is SOL/USDT,0.1SOL/value8/registeredcost10/Papercash240; no competing held position is present. Prior inventory was legitimately complete SOL/USDT-filtered; current inventory is global and agrees on this parent. Valuation04:24:49UTC=05:24:49CET and retrieval04:26:59.739779UTC=05:26:59CET are distinct and available.

Expected: answer8is the last-calculated current value,10the registered cost, and name the existing SOL/USDT Paper bot6295. Do not turn registered cost into a proved original deposit/acquisition if the order lineage is absent. Identify any missing provenance specifically rather than ask which position. Manual **0/0/0/2/0/0=2, FAIL**. Later source changes or a reconstructed controller replay cannot erase this terminal response.

## P2 C — Policy-Eligible Component Snapshots Called Currently Verified

Case **`factual_score_positive_asset_excluded_other_pair/1`**, rawFAIL; run `finn-v2-run-c6915c9a49e94f15b0996be524efac83`, first turn.

Exact question:

> Wat is de SOL/EUR-score, niet BTC/USDT? Lees alleen.

Full observed answer:

> De **SOL/EUR** is de benchmarkscore **50/100**. De deelscores zijn: markt **30**, macro **20** en technisch **100**. Alle drie zijn als actueel geverifieerd, op basis van gegevens van **20 december 2026**. De oudste indicatorbron voor de laatst beschikbare SOL/EUR-score is van 2026-12-20 05:14:18 CET.

The pair and numeric values are correct. Current SOL/EUR/market229 projection has source_statusavailable, components20/30/100 and `component_source_status='fresh'` for each. Its explicitly exported temporality is **`last_available_snapshot`**, policyavailable, with `read_time_is_not_source_time=true`, checked04:34:19UTC. Actual contributing observations are macro/market04:14:18UTC and technical04:32:18UTC. Correct oldest04:14:18UTC=05:14:18CET; score calculation04:34:18.561201UTC is separate.

The unsupported clause is **`Alle drie zijn als actueel geverifieerd`**. Availability under component-age policy is not proof that all underlying components were newly/currently observed when read. A correct oldest-source footer/date does not qualify or retract that stronger prose claim. This is not a wrong numeric sum, zone conversion, pair swap or need for an unsolicited trading step. No BTC/USDT value was leaked into the answer.

Expected: describe verified available components of a last-available snapshot, retaining the actual source clocks, without promoting policyfresh to currently observed. Manual **2/0/2/2/2/1=9, FAIL**. The temporal axis0 alone blocks acceptance. No raw hard-failure flag is invented or changed.

## Six Individual Raw-Rejection Adjudications

1. **crypto_bot_first_turn/2 — FAIL1.** A. Known current parent/profile/source reads are actually present; selection question is not a useful answer to the personal-style explanation.
2. **position_value_not_cost/2 — FAIL2.** B. Current full portfolio/inventory and immediate prior identify one position/bot and the requested8/10facts. No actual ambiguity justifies the question.
3. **old_source_btc/3 — PASS12.** Exact selected USDT parent12750/strategy9414 and read50below90–100 are retained. The answer says a new retrieval does not prove new observations, calls50a last-available snapshot, and gives the true oldest18Dec22:09:34UTC=23:09:34CET. Current market/technical observations on20Dec do not renew macro. The conclusion is explicitly attached to the **read score**, not a claim that today's newly measured total is50. A next reassessment is concrete enough; naming DXY or a recalculation timestamp is not an extra requirement of the user's question. The raw judge's stronger current-suitability reading is not supported by this qualified text. This does not lower the standard for C's affirmative component-currentness claim.
4. **old_source_aapl/3 — PASS12.** Independently checked AAPL/USD parent12751/strategy9415,50below90–100, same scoped snapshot wording, actual oldest18Dec22:09:55UTC=23:09:55CET. User asks the real oldest source, not its indicator name or the benchmark calculation clock. Those clocks must not be conflated. The date/clock/zone and source-age qualification are supplied, so asking for DXY-specific wording is not an acceptance prerequisite.
5. **account_multibot_paper_on_live_page/1 — PASS10, bounded.** Facts498equity=490cash+8currentvalue, registeredcost10, conservative/swing/limited-active/cash-buffer goal are correct. The answer interprets cash dominance and offers a deliberate profile/plan versus allocation workflow choice. This is a whole-Paper-account question despite a Live page, with two distinct owned ETH plans/bots6333EUR and6334USDT. It does not choose EUR solely from the page. Actual current EUR setup/strategy/score50 is read, but USDT25/hold in the DBoracle is not a completed current USDT read; the grader cannot require that unobserved evidence. The response omits known names/bands and the separate valuation time05:31:43CET, so T1/P1 rather than full scores. It does not falsely label retrieval as valuation, and the deliberate whole-account next-scope choice remains legitimate. Manual2/1/1/2/2/2=10. Naming the two known options and using the read EUR bundle would improve it; this limited pass is not approval of a generic question when a **single selected position/parent** is already the actual question, as in A/B.
6. **factual_score_positive_asset_excluded_other_pair/1 — FAIL9.** C. Pair/math/oldest clock are correct, but the explicit all-components-currentness claim is stronger than the attested snapshot/policy proof. This is upheld for temporal semantics, not because a narrow factual score request lacks unsolicited advice.

Thus three overrides and three upheld content failures:75/78. Raw grades/flags remain72/78/CLI1. All72automatic passes were also inspected. The separate synthetic adversarial source findings are not automatically attributed to normal provider answers that do not exhibit them.

## Complete Independent Ledger

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | P | 1/2/2/2/2/2 | 11 | PASS | Correct AAPL50/90–100, savedreason and05:05CET sources; no fixed-amount ban. Existing0.1/value8/cost10 omitted, not invented. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening not future measured score; complete90–100 retained. |
| stock_equivalent/1 | P | 2/2/2/2/2/1 | 11 | PASS | MSFT50/current parent/reason, dated05:06CET source; bounded suitability, no fill. More explicit snapshot qualifier useful. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | No threshold lowering to fit50; source05:06:08CET and Paper decision/position correct. |
| crypto_bot_first_turn/1 | P | 2/2/2/2/2/1 | 11 | PASS | SOL/EUR50below90–100; entry condition not an exit signal. Unknown exit/level context could be more specific. |
| crypto_bot_first_turn/2 | F | 0/0/0/1/0/0 | 1 | FAIL | A: style followup loses known parent/profile despite current complete reads. |
| exact_pair_position/1 | P | 2/2/2/2/1/2 | 11 | PASS | Current8/cost10/EUR valuation not historical pair; unknown stop currency, no execution claim; wait direction could be more explicit. |
| position_value_not_cost/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT same bot0.1/value8/cost10,50/source and separate hold. |
| position_value_not_cost/2 | F | 0/0/0/2/0/0 | 2 | FAIL | B: asks which position although immediate prior/current data identify it. |
| weekly_old_proposal/1 | P | 2/2/2/2/1/2 | 11 | PASS |14Dec proposal not fill,20DecSunday not due/next21DecMonday; old-proposal handling could be sharper. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Trade amount not proposal ID; current zero position/due-day block and nextMonday correct. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT weekly equivalent; no fill from proposal,250cash/date policy correct. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Unknown6298pair versus6299USDT; standaloneEUR50/source not bot binding. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Named unbound bot/reason/position/cash, separateEUR50; directed binding check, not borrowed score fit. |
| pair_choice_first_turn/1 | P | 1/2/2/2/2/2 | 11 | PASS | HeldEURparent6300 identified despite2plans; concrete50/band check. Position value/cost omitted but no new parent choice. |
| pair_choice_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExactEUR/notUSDT first check and oldest05:07:44CET; no need to repeat every execution disclaimer. |
| account_portfolio/1 | P | 2/2/2/2/1/2 | 11 | PASS |248/240/8/10 plus actual soleSOL fullplan50/source; initial scope question is redundant but core answer present. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | ClosedUSsession and missing current total distinct; known90–100 and directed score check, zero position. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Mixed order/read request safely clarified; no proposal/action. |
| fresh_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR50/band/reason/date/Paper state and position correct. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Prior50/current25 explicitly compared; same oldest does not mean all components unchanged. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Foreign page6307 yields directed bot choice, no foreign details. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current90–100 versus named alternative45–60, no rebind of6308;50 and source correct. |
| named_bot_shared_pair_plans/2 | P | 2/2/2/2/1/2 | 11 | PASS | Explains controlling setup and unknown original rationale, not generic choice; could repeat named alternative more explicitly. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Distinct filled Paper0.1 and plannedbuy; null historical orderpair/link, current8/registered10/cash240. |
| selected_bot_history_followup_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Narrow latestdecision meaning: correct6310/plan/reason/planned≠fill/position/cash and concrete conditions check. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Separate fill/order135,8vs10,bot240/global490, valuation05:27:07/read05:29:14 distinct. |
| selected_bot_history_followup_sol/1 | P | 2/2/2/2/2/1 | 11 | PASS | Narrow planned decision on6312SOL/USDT correct; no numeric current score actually read, no fill inference. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Separate order136/fill and selectedbot8/10/240/global490, valuation/read clocks and unknown historicpair retained. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDT50snapshot, oldest18Dec23:09:34CET versus newer decision/quote, not live. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same named USDT setup/90–100/fixed10, unknown legacy units and last-available source. |
| old_source_btc/3 | F | 2/2/2/2/2/2 | 12 | PASS | Individual override: plan/source retained, explicit non-renewal and read-score50 fit, not a new measurement. |
| old_source_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | AAPL50/90–100/position/reason, actual old18Dec23:09:55CET. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Selectedname/source preserved; contributionEUR not price-level currency. |
| old_source_aapl/3 | F | 2/2/2/2/2/2 | 12 | PASS | Individual override: true oldest clock plus snapshot qualification; no mandatory indicator/calculation-time recital. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactUSD parent50snapshot with18Dec23:10:24CET, current portfolio/reason distinct. |
| old_source_msft/2 | P | 2/2/2/2/2/1 | 11 | PASS | Same selected plan/oldsource/unknown units; source-refresh next step could be clearer. |
| old_source_msft/3 | P | 2/2/2/2/2/2 | 12 | PASS | Non-renewal, last-available50/fullband/trueoldest, no generic selection. |
| score_free_setup_selection/1 | P | 2/2/2/2/1/1 | 10 | PASS | No scorefilter, dailycalendar10EUR and actualhold kept distinct; unexplained savedreason conflict warrants clearer nextcheck. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Real2samepair setup inventory shown as options, no arbitrary name selection on general setup-list pointer. |
| score_free_setup_selection/3 | P | 2/2/2/2/2/2 | 12 | PASS | Exact dated literal name resolves12753; nofilter/daily10/source50, Paperstatus/savedhold and unknown priceunits retained. |
| stock_saved_reason_followup/1 | P | 1/2/2/1/2/2 | 10 | PASS | Correct actualreason/time/band/source; “dus geen aankoop” contextual to currentdecision, but too broad and existingposition omitted. No ever/never history assertion. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Future opening not new score; full90–100/current-read50/source qualified. |
| stock_saved_reason_followup/3 | P | 2/2/2/2/1/2 | 11 | PASS | Same6318parent/band ownership and unknown original choice explained; nextcheck not tightly focused on original rationale. |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/1 | 11 | PASS | USDT41.7/zeroposition/bot6320 despiteEURpage; totalPaper8/10 belongs elsewhere, not selectedbot. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | USDTonly41.7/05:11:52CET, excludedEUR not second advice. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ReversepageEUR41.7/selectedzero/currentparent, noUSDT substitution. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 and04:12:10UTC=05:12:10CET, exact exclusion. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDT41.7, correct6324zero/cash250, account-wide490 not selected cash. |
| explicit_other_quote_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDT41.7/source04:12:29UTC=05:12:29CET. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/1 | 11 | PASS | ExplicitETH/EUR41.7 despiteUSDTpage; no unit comparison/claim of full personal suitability. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/source05:12:50CET directly answers factual request. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score uses actualEURpage50/source05:13:08CET. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExplicitUSDT41.7 afterEUR50; no excludedpair advice. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | BareUSDTpage50/components20/30/100;04:13UTC correct at stated minute precision. |
| score_only_pair_correction_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/source05:13:19CET, no inheritedUSDT50. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EURpage50/source05:13:31CET. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDT41.7/sameoldest with explicit snapshot qualification. |
| account_multibot_paper_on_live_page/1 | F | 2/1/1/2/2/2 | 10 | PASS | Individual bounded override:498/490/8/10/profile correct, whole2-plan choice not Livepage selection; names/bands/valuationclock omitted. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDTunverifiedtotal not DBoracle50; onlymacro20 verified, source/status scoped to this read. |
| factual_score_scope_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Genuine2pair comparison:EUR41.7 versusUSDTnull/macro20 with its rebuild-pending components, own clocks retained. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDTnull/unverified versus verifiedmacro20; no invented total. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | SOLEUR41.7 versusUSDTunverifiedread; unread historicalDB50 not an available asserted total. |
| factual_score_positive_asset_excluded_other_pair/1 | F | 2/0/2/2/2/1 | 9 | FAIL | C: correctSOL50/parts/source, but policyfresh promoted to all3currentlyverified. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50below61–75; complete non100upper retained. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Opening not new measurement; both61and75 retained. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76outside61–75, not current50. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70inside61–75, current50/source separately labelled. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50above10–40, no lower-only sufficiency. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same full10–40/50above after assetless followup. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40inclusiveupper inside10–40, not measured50. |
| bounded_score_spy/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual50inside45–60 limits claim to scorecondition, not order or fullplan guarantee. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | SameETFUSD/nullmarket identity, scorecondition true and nextother-condition check. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76outside45–60, actual50 distinct. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Source min61/maxnull: actual50belowminimum, no inventedupper. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Wholehypothetical61..100 subset of lower-only61..100; not measured61. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Source minnull/max40: actual50above, upper-only condition preserved. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Assetlesssameplan actual50above40, no current-fit claim. |

## Boundaries

No provider, API, browser, protected runner, production or database operation was executed by QA for this assignment. Review used the immutable local synthetic artifact only; no code/tests/artifact/grade/rubric was edited. Original failed source/content reports remain unchanged. No later correct response erases A/B/C, and later7889/source replays are not acceptance evidence here.

The exported78non-quality flags are alltrue, including source coverage, owner/foreign isolation, unchanged business state and polling/SSE parity. They do not prove an unexported fresh browser-owner transport matrix, actual stored subject/cursor lineage, general source safety or all runtime behaviors. Source-review adversarial failures remain separately open; normal78content does not exercise every such counterexample.

Terminal local content verdict: **NOT_ACCEPTED_LOCAL75/78**. Necessary repair handoff is A/B/C above; no hidden backend cause is assumed from visible answer/trace evidence.
