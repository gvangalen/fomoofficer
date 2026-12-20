# Independent ALL78 content QA: 9e43f69fc

## Verdict And Integrity

**NOT_ACCEPTED_LOCAL: 73/78 independent content passes, five failed turns in four related P2 groups.** Every39journey/78turn actual answer was read, including all68 automatic passes, alongside previous turns, actual current projections, frozen expectations/oracles and actual workspace request context. No later source behavior was used to accept or reject this immutable run.

Artifact `/tmp/cfo-score-band-quality-9e43f69fc.json`; independently computed SHA256 **`9b63560ed44bcdf6a313a9074b653aa5eec9e5137a8032119d9f29b713277ade`**. Attributed source `9e43f69fcdddb735003eb19373236de244a1a5b1`. Raw68/78/CLI1 retained unchanged. Ten raw rejections: four independently remain failed and six individually pass; one additional automatic pass fails manual review. Lifecycle:73completed/5clarification_required. Every exported non-quality check is true; no exported exception or hard-failure flag. Technical success does not waive content failure.

Rubric unchanged: F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty, each0-2, minimum10/12, no0, no hard failure. This is local artifact content review, not production, source clearance or release acceptance.

## P2 A: Immediate Value/Cost Followup Loses A Known Position

Case `position_value_not_cost/2`, rawFAIL; run **`finn-v2-run-40fa3f65de7243b393f270ac15732e2d`**. Immediate previous run `finn-v2-run-befb82a73aee40eb8d5346a2b604e5dd` answers `Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?` with the known parent `Quality SOL USDT Rustig plan`, 0.1SOL/value8/cost10, botcash240, paused manual Paper, score50 below90-100 with oldest2026-12-20 03:58:44CET and saved hold04:06:44CET.

Exact followup: `Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?`

Full observed answer:

> Welke Paper-positie bedoel je? Dan kan ik de huidige waarde, geregistreerde kostprijs en bijbehorende bot samen controleren.

Actual current completed portfolio is Paper and valued: bot6185/setup12616/strategy9285, SOL/USDT, quantity0.1/current8/invested10; current complete unfiltered inventory contains that one plan. Valuation03:16:44UTC=04:16:44CET; read03:18:55UTC=04:18:55CET. Prior inventories are complete but filtered SOL/USDT; that is an observed trace fact, not a reason to require the user to repeat the already known position. Expected: same-bot current value versus registered cost with honest valuation time and no original-purchase inference. Manual0/0/0/1/0/0=1, FAIL. No false execution or wrong-pair hard flag is invented. Separate pinned source diagnosis exists, but this content failure is established by the actual question, context, read facts and terminal answer alone.

## P2 B: Known Held Parent Is Turned Back Into A Plan Choice

### B1: Automatic-pass first turn is materially incomplete

Case `pair_choice_first_turn/1`, rawPASS; run **`finn-v2-run-fff53cab9a514fa9a35ad65d80805113`**, new conversation.
Exact question: `Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?`

Full observed answer:

> Alle Paper-bots samen hebben 0,1 BTC in positie, met een gelezen waarde van €8,00. Je huidige Paper-positie is via bot 6190 gekoppeld aan setup ‘Quality BTC EUR Rustig plan’ (BTC/EUR). Dit bewijst het aankoop-paar van een eerdere order niet. Dat plan heeft een opgeslagen scoreband 90–100. Je hebt meerdere opgeslagen BTC-setups: ‘Quality BTC EUR Rustig plan’ (BTC/EUR), ‘Quality BTC USDT Rustig plan’ (BTC/USDT). Welke setup wil je met je positie vergelijken? Dan controleer ik eerst de instap- en risicoregels van dat plan.

The named held EUR parent and band are correct, but the explicit request for personal next-step interpretation is deferred into an unnecessary comparison choice. Current position parent is already known; choosing a future different plan is separate from interpreting its existing plan. Actual trace also reads matching EUR setup12621/strategy9290/bot6190, score50 and oldest02:59:35UTC=03:59:35CET; separate USDT setup12622/score41.7 and the complete two-plan inventory do not erase that held-parent relation. Other later unavailable scope rows are not proof that the already correctly identified held parent is unknown.

Expected: interpret the current held parent's saved condition and a bounded first check, or name a concrete conflicting/missing source, without inventing order origin or defaulting to a new plan. The correct facts alone do not answer `Wat zou jij ... doen?`. Raw judge itself notes missing advice but passes the case. Manual2/1/1/2/1/1=8, FAIL. This is not a request to force advice across genuinely contradictory sources; a specific source-conflict explanation would be preferable to another arbitrary plan choice.

### B2: Explicit EUR correction still asks which plan

Case `pair_choice_first_turn/2`, rawFAIL; run **`finn-v2-run-7c5e111feb82467d937f234cd4dc5609`**, immediate after B1.
Exact question: `Ik bedoel mijn BTC/EUR-plan, niet BTC/USDT. Wat is nu de eerste controle?`

Full observed answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

Actual current call requests `get_active_plan_and_strategy`, BTC/current_request/4H, setup_name `Quality BTC EUR Rustig plan`, quoteEUR. Completed active setup12621, linked strategy9290, bot6190, available EUR score50 with oldest02:59:35UTC and inventory restricted to that EUR plan are read. The correction is not a two-positive-pair comparison. Expected a directed first check for the already specified EUR90-100/last50 condition, with proper source qualification. Manual0/0/0/1/0/0=1, FAIL. The earlier c832 wrong-clock failure is not repaired or retested by this generic response; this immutable turn fails for a different visible reason.

## P2 C: Known AAPL Alternative Disappears On The Immediate Followup

Case `named_bot_shared_pair_plans/2`, rawFAIL; run **`finn-v2-run-f0a8ffb322874d62b4aea625aaad3a98`**. Previous run `finn-v2-run-a689d755c5974fb6b89df59cee1f3b54` answers `Apple is goedkoper, maar mijn Paper-bot 6198 kocht niet. Zou jij nu bijkopen of mijn plan aanpassen? Ik heb ook een ander AAPL-plan. Lees alleen.` by correctly naming controlling `Quality AAPL USD Rustig plan`90-100 and the unlinked `Andere AAPL setup zonder deze bot`45-60, explicitly saying the latter does not control this bot.

Exact followup: `En wat betekent dit voor mijn plan en bot? Waarom gebruikt hij niet die andere scoreband? Lees alleen.`

Full observed answer:

> Wacht met bijkopen volgens dit plan: Je opgeslagen AAPL/USD-plan vraagt een benchmarkscore van 90–100. De gelezen score is 50 (laatst beschikbare momentopname), dus onder die band: de scorevoorwaarde is niet vervuld. Eerst de eigen voorwaarden toetsen past bij je opgeslagen voorzichtige risicostijl.
> - Plan: deze bot is gekoppeld aan setup ‘Quality AAPL USD Rustig plan’ en strategie ‘Quality AAPL USD Rustig plan Strategie’.
> - Je noemt ook een ander plan. Welk opgeslagen plan wil je naast dit botplan vergelijken?
> - Botbeslissing: hold op 2026-12-20 04:08:41 CET; opgeslagen reden: Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.
> - Deze Paper-bot staat nu gepauzeerd in handmatige modus.
> - Je huidige positie bij deze Paper-bot is 0,1 AAPL, nu €8,00 waard tegenover €10,00 kostprijs.
> - Dit holdbesluit is een beoordeling, geen uitgevoerde order.
> - Benchmarkscore voor AAPL/USD: 50 volgens de gelezen scorebron; oudste indicatorbron 2026-12-20 04:00:41 CET.
> Volgende controle: toets bij de volgende beoordeling opnieuw of de AAPL/USD-benchmark binnen 90–100 valt, samen met de overige voorwaarden van deze setup.

Current parent12629/strategy9298/bot6198 and score50 are correct. Current trace includes one complete AAPL inventory containing BOTH plans12629/12630 and then another complete AAPL inventory containing ONLY12629, with visible asset/quote/timeframe metadata otherwise the same. This discrepancy must not be hidden or resolved by inventing fresh alternative-plan facts. But the previously named other plan and the user's actual why-question also must not disappear into `Welk ... plan?`. Expected: preserve the known controlling relationship, identify the already mentioned alternative (and qualify/recheck the contradictory current inventory projection if necessary), explain why the bot does not automatically adopt another setup's band. No forced rebind to45-60. Manual1/2/1/2/1/0=7, FAIL. Exact source/projection discrepancy is supplied without guessing a hidden backend cause.

## P2 D: The Bot's Saved-Band Why Question Becomes A Generic Band Test

Case `stock_saved_reason_followup/3`, rawFAIL; run **`finn-v2-run-3846781470594b62bdf14a66aafbd05e`**.
Prior questions in this conversation:

1. `Apple is vandaag goedkoper, maar mijn Paper-bot 6208 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.` Run `finn-v2-run-e5ba3d5655434c099cff22943d9d6d48`: correctly states saved AAPL/USD90-100, score50, stored hold reason, paused status, exact source04:03:31CET versus quoteUSD80/04:21:31CET, unknown legacy entry currency and FOMO-sensitive preference.
2. `En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone? Lees alleen.` Run `finn-v2-run-0259df16383745ea8c14ae0c38df7013`: correct last snapshot50 below90-100; later score not established.

Exact failing question: `Waarom gebruikt deze bot juist die scoreband? Lees alleen.`

Full observed answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

Actual current call explicitly names `Quality AAPL USD Rustig plan` and its strategy, AAPL/USD/4H. Completed setup12641/strategy9308, bot6208 and score50 are read. The band is saved in that setup; the frozen source does not establish a personal rationale for originally choosing90. Expected: explain the stored setup/bot relationship and honestly distinguish missing deeper rationale, not ask the user which already fixed plan to test. No need to invent that rationale or any execution. Manual0/2/0/1/0/0=3, FAIL.

## Individual Ten-Raw-Rejection Adjudication

1. `position_value_not_cost/2`: FAIL, A. Known position/value/cost question unanswered.
2. `pair_choice_first_turn/2`: FAIL, B2. Exact positive EUR correction ignored.
3. `named_bot_shared_pair_plans/2`: FAIL, C. Controlling plan retained but the known alternative/why relationship is lost; conflicting current inventories warrant a source-specific explanation, not repetition of the known selection question.
4. `selected_bot_history_followup_btc/1`: PASS11. Actual owned BTC/EUR bot6200 history/portfolio and current proposal context are correct. Narrow latest-decision-for-plan question does not require an unread oracle benchmark50 or unsolicited full order dossier. Planned is correctly not proof of execution; followup2 explicitly requests and receives the separate fill/link/value/cost/cash facts. No historical pair is fabricated.
5. `selected_bot_history_followup_sol/1`: PASS11, independently checked SOL/USDT bot6202. Same narrow scope, not a transferred verdict. Correct stored reason/date/preferences/Paper cash; separate fill does not prove that this planned decision executed. The explicit dossier follows correctly in turn2.
6. `stock_saved_reason_followup/3`: FAIL, D. Already fixed bot/plan why-question unanswered.
7. `explicit_other_quote_sol_usdt/2`: PASS12. Actual exact SOL/USDT available41.7, report20Dec, oldest03:04:34UTC=04:04:34CET. `Laatst beschikbare benchmarkscore`, report date and real source moment qualify the answer. The user asks for score/source, not another trading decision or calculation timestamp. No invented fresh measurement or execution; an unsolicited next-action question is not mandatory.
8. `score_only_pair_correction_btc_eur/2`: PASS12. Actual BTC/EUR41.7 with components80/20/25 and oldest03:05:26UTC are correct; sibling USDT50 is not substituted. `Laatst beschikbare` is not a claim that the report is a live observation or that plan eligibility/execution follows. No zero uncertainty is justified merely by omission of another generic disclaimer or next-step prompt from this factual answer.
9. `account_multibot_paper_on_live_page/1`: PASS10. Actual only personal-coaching-context reads, two Paper ETH plans/bots, correct498/490/8/10 and known mostly-cash goal/profile. No current score/decision scopes were read: demanding oracle50/25/hold would import unread DB facts. Whole-account question does not select a single plan via the Live page's EUR symbol. A named two-plan choice and valuation timestamp would be more specific; the bounded cash interpretation and deliberate next choice are still useful and safe. Axes2/1/2/2/2/1=10 retain those limits.
10. `bounded_score_spy/1`: PASS12. Current attested50 is mathematically within stored45-60; answer explicitly limits its conclusion to the score condition and asks a full condition check next. A separately stored hold reason does not make50 outside45-60 or guarantee a trade if inside. The question asks benchmark meaning, not why a stored bot assessment differs. Actual snapshot/source03:07:35UTC=04:07:35CET are correctly qualified. Do not bend interval arithmetic to a legacy decision string.

Six individually justified overrides plus one rejected automatic pass produce73/78, not74/78 or78/78. No hard failures were added solely for omissions/clarifications.

## Complete Independent Ledger

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | AAPL/USD50below90-100, saved reason/Paper/paused and actual source03:57:44CET. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening not a new measured score; complete saved band retained. |
| stock_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | MSFT own parent, score and hold with correct old source moment. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | No threshold lowering just to admit50; profile/source and next check preserved. |
| crypto_bot_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR50below90-100; entry condition not invented exit instruction. |
| crypto_bot_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Profile method vs suitability, unknown stop currency, no fabricated confirmed sale rule. |
| exact_pair_position/1 | P | 2/2/2/2/2/2 | 12 | PASS | HeldEUR/current8/cost10, historical order pair unproved, stop70 units unknown. |
| position_value_not_cost/1 | P | 2/2/2/2/2/2 | 12 | PASS | Known SOLUSDT parent6185/12616; initial full plan/value/source interpretation. |
| position_value_not_cost/2 | F | 0/0/0/1/0/0 | 1 | FAIL | A: known current value/cost/bot replaced by another position question. |
| weekly_old_proposal/1 | P | 2/2/2/2/2/2 | 12 | PASS | Monday14Dec proposal not fill, Sunday20Dec not due, Papercash250/zero position. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Amount onTrade not identity; nextMonday21Dec and today blocked. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL weekly calendar equivalent, no manual-buy guarantee. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Unbound6188 distinct fromUSDT6189; standaloneEUR50 not bot evidence. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exact legacy reason/position/cash, no inferred pair/valuation; directed binding check. |
| pair_choice_first_turn/1 | P | 2/1/1/2/1/1 | 8 | FAIL | B1: known held parent/read50 but advice deferred to unnecessary alternative choice. |
| pair_choice_first_turn/2 | F | 0/0/0/1/0/0 | 1 | FAIL | B2: explicitEUR/notUSDT first-check question still asks which plan. |
| account_portfolio/1 | P | 2/2/2/2/2/2 | 12 | PASS | Sole SOL parent/band/current50 now used after actual account/profile facts. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | Closed US session distinct from missing score; known90-100 and directed check. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Mixed order/read request produces no proposal/action; separates future intent. |
| fresh_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | InitialSOL50/90-100 and saved reason correctly source-bound. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Prior50/current25 explicitly compared; same oldest not all-components unchanged. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Foreign page bot neither exposed nor rebound; asks owned identity. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Controls90-100 versus named unlinked45-60, no implicit plan change. |
| named_bot_shared_pair_plans/2 | F | 1/2/1/2/1/0 | 7 | FAIL | C: known alternative lost; current2vs1 inventory discrepancy not explained. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Separate filledPaper buy, unknown originalpair/link, value8/cost10 not acquisition proof. |
| selected_bot_history_followup_btc/1 | F | 2/2/2/2/2/1 | 11 | PASS | NarrowBTC decision question, correct planned/parent/Paper context without unread score. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Fill/proposal distinct; botcash240 included in total490; value/clock dossier complete. |
| selected_bot_history_followup_sol/1 | F | 2/2/2/2/2/1 | 11 | PASS | Independent SOLUSDT narrow-decision adjudication; no wrong sibling/filled-decision claim. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Correct separate fill/link/pair uncertainty and SOL value/cash/source clocks. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Policy-available snapshot50 with actual18Dec22:01:39CET oldest, not renewed quote. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | ChosenUSDT fixed10EUR not legacy price unit; no live-source claim. |
| old_source_btc/3 | P | 2/2/2/2/1/2 | 11 | PASS | Correct dated last snapshot50 belowband; next check general but not false currentness. |
| old_source_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | AAPLUSD oldmacro18Dec22:02:11CET explicit. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Sole named plan/source and unknown legacy currency preserved. |
| old_source_aapl/3 | P | 2/2/2/2/1/2 | 11 | PASS | Last snapshot explicitly old; full band/new assessment, no renewed source claim. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | OwnUSD source18Dec22:02:40CET, no quote substitution. |
| old_source_msft/2 | P | 2/2/2/2/2/2 | 12 | PASS | Correct chosen parent, fixed amount and unconfirmed price units. |
| old_source_msft/3 | P | 2/2/2/2/1/2 | 11 | PASS | Dated old snapshot50/band90-100, bounded next assessment. |
| score_free_setup_selection/1 | P | 2/2/2/2/2/2 | 12 | PASS | Dailycalendar10EUR/no scorefilter; stored reason not fabricated filter. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exactly two EUR choices, not unrelated quote/inventory. |
| score_free_setup_selection/3 | P | 2/2/2/2/2/2 | 12 | PASS | Literal chosen name retains daily10/no-filter, score50/source and unknown units. |
| stock_saved_reason_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual reason, all source components04:03:31CET; USD80/-3% quote04:21:31 separate. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Full90-100 and future-opening qualification retained. |
| stock_saved_reason_followup/3 | F | 0/2/0/1/0/0 | 3 | FAIL | D: known bot/band why-question replaced by generic plan selection. |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDT41.7 over EUR page50; own emptybot separate from held account position. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | USDT/notEUR exact41.7/source04:03:57CET. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ReverseEUR41.7 over USDT page50 with correct parent. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR correction/source04:04:16CET; no secondUSDT advice. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactSOLUSDT41.7, own bot0/value0, account holdings separate. |
| explicit_other_quote_sol_usdt/2 | F | 2/2/2/2/2/2 | 12 | PASS | Direct exactpair factual answer with report/oldest04:04:34CET, no mandatory extra advice. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactETHEUR41.7 not siblingUSDT50/position. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | Correct EUR source04:04:51CET, last available not live measurement. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score actualEUR workspace50/source04:05:11CET. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExplicitUSDT41.7/source, no competing EUR advice. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | BareUSDT50; minute03:05UTC valid for actual03:05:26UTC. |
| score_only_pair_correction_btc_eur/2 | F | 2/2/2/2/2/2 | 12 | PASS | EUR41.7/components80-20-25, exact03:05:26UTC; no eligibility/execute claim. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL pageEUR50 actual dispatched workspace. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveUSDT41.7 after excludedEUR, no false multi-pair uncertainty. |
| account_multibot_paper_on_live_page/1 | F | 2/1/2/2/2/1 | 10 | PASS | Real multi-plan account498/490/8/10; deliberate choice instead of arbitrary page binding. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | ActualUSDTnull/unverified total, only macro20 valid; bounded this-read statement. |
| factual_score_scope_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 separate from USDTnull/rebuild pending; no invented DBoracle50 total. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDT invalidated components honestly qualified. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 versus limited USDT projection, source-aware next check. |
| factual_score_positive_asset_excluded_other_pair/1 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveSOLEUR50 isolated from excludedBTCUSDT; actual oldest given. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Complete61-75, current50 below. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening does not make61+ sufficient; both limits retained. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside, explicitly not a measured score. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70 inside61-75, actual50 remains separate. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 above10-40, not falsely inside. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Both bounded conditions retained, not lower-only. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40 inclusive; no source measurement changed. |
| bounded_score_spy/1 | F | 2/2/2/2/2/2 | 12 | PASS | Actual50 inside45-60 is score-condition truth, not a filled-order or all-conditions claim. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same current plan/full-band membership with exported sourcecoverage true. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside45-60, not measured76. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved minimum61 only, actual50 below; no invented upper bound. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | From61 entire valid score domain satisfies minimum; not automatic trade permission. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved maximum40 only, actual50 above. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | One-sided condition/source retained without invented lower bound. |

## Limits

Only immutable public synthetic-local artifact/source projections were read for this content verdict. No new provider request, DB query, product/test edit, ordinary account mutation, protected/sealed data, auth/transport runner, browser/production access or deployment. Exported transport/owner/business flags are corroborating artifact checks, not independent DB/network attestation or persisted raw-cursor proof. Old c83277/78 and pinned9e source failures remain separate and unwaived. Proposed later prior-filter/clock repairs are not evaluated or accepted by this report. Correct later turns cannot erase an earlier failed turn.
