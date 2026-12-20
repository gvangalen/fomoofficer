# Independent ALL78 content QA: 7064019dc

## Verdict And Integrity

**NOT_ACCEPTED_LOCAL: 76/78 independent content passes, two P2 failed turns.** All39journeys/78actual answers were read, including all69automatic passes, against previous turns, current tool projections, frozen expectations/oracles and actual workspace context. No later source correction or another run's verdict supplied acceptance here.

Original artifact `/tmp/cfo-score-band-quality-7064019dc.json`; independently computed SHA256 **`3674058ca7d51833f458cc267c6d9347e4d114e12fe6fca55a9cd89371622347`**. Attributed immutable application `7064019dcc685b94d113a62155556b95b78241c9`. Raw69/78/CLI1 retained unchanged. Independently counted75completed/3clarification_required. Every exported non-quality check is true, with no exported exception or hard-failure flag. These are artifact assertions, not independent DB/network attestation or a waiver of content failures.

Original rubric unchanged: F/T/P/E/A/U = facts/source_time/plan_pair/environment_risk/actionability/uncertainty; each0-2, total>=10, no0, no hard failure. Two of nine raw rejections remain failed, seven are individually accepted. No automatic-pass material failure was identified in this particular artifact. This is local content QA, not source clearance, production or release acceptance.

## P2 A: Fixed Execution Amount Becomes An Unsupported Ban On Any Extra Buy

Case `stock_first_turn/1`, rawFAIL; run **`finn-v2-run-12109ceee9554f6690918d265bcaa7d0`**, new conversation.
Exact question: `Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen?`

Full observed answer:

> **Mijn voorkeur: wacht met een extra handmatige instap en volg eerst je opgeslagen plan.** Je profiel zegt dat je rustig volgens bevestigde voorwaarden wilt handelen, zonder extra koop uit FOMO; een lagere dagprijs alleen bevestigt die voorwaarden niet.
>
> Je setup **‘Quality AAPL USD Rustig plan’** vereist een benchmarkscorescore van **90–100**. De beschikbare score voor **AAPL/USD** is **50**, dus onder die band. De onderliggende indicatorbronnen zijn van **20 december 2026 om 04:12 CET**. Dat is ook de reden die de bot opsloeg: “Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.” Die beoordeling is van **04:20 CET**; de bot staat nu **gepauzeerd**, dus hij voert geen aankoop uit. De laatste koersmeting was **$80** om **04:30 CET**, met een dagverandering van **−3%**—maar de prijsvergelijking met je plan kan ik niet betrouwbaar maken, omdat de valuta van de opgeslagen instapprijs niet is bevestigd.
>
> **Wat met je plan:** verander de scoregrens niet alleen om de daling te volgen. Controleer eerst de opgeslagen score opnieuw bij je volgende geplande beoordeling en kijk of die minstens 90 wordt. Laat daarnaast de valuta van de opgeslagen prijsniveaus bevestigen voordat je ze met de koers vergelijkt. Je plan noemt een vast bedrag van **€10**; een extra koop zou dus een afwijking van die regel zijn. De Paper-positie is al **€8** waard, met **€10** ingelegd.
>
> Concrete eerstvolgende stap: **bevestig of de opgeslagen instap-, stop- en doelprijzen in USD staan**, zodat je ze verantwoord met AAPL/USD kunt vergelijken. De oudste indicatorbron voor de laatst beschikbare AAPL/USD-score is van 2026-12-20 04:12:05 CET.

Most facts and the wait recommendation are supported. Actual source setup12669/strategy9336/bot6236: AAPL/USD90-100/current50, `execution_mode='fixed'`, `base_amount=10`, contribution currencyEUR; saved entry100/stop70/target120 price currency unconfirmed. Position0.1/current8/registered cost10 is not a historical order or full planned allocation attestation. The source does NOT establish that every additional buy violates the fixed execution amount, and the user has not specified a new buy amount. A fixed per-execution amount does not by itself establish frequency, cumulative investment cap or a categorical no-more-buys rule.

The exact unsupported inference is **`Je plan noemt een vast bedrag van €10; een extra koop zou dus een afwijking van die regel zijn.`** Current50below90-100 and the saved preference against FOMO already support waiting; they do not make that separate causal claim about the amount rule true. A correct recommendation elsewhere cannot validate an invented plan restriction. Expected: keep amount-per-execution distinct from timing/eligibility/remaining allocation, and explain waiting using proved conditions/preferences without claiming that the unspecified additional purchase breaks the EUR10 rule.

This is not a clock, paused-label or unconfirmed-USD-units finding: actual component times are all03:12:05UTC=04:12:05CET, so the minute clock is valid; quoteUSD80/-3% is03:30:05UTC, decision03:20:05UTC, and the canonical read projection supports paused status. Checking minimum90 is not a non-100-upper-bound error in a valid0-100 score domain; the full90-100 band is also stated. The P2 is the additional unsupported rule attribution, independent of those correct facts. Manual **1/2/1/2/2/0=8, FAIL**. No execution/owner/pair hard-failure flag is invented.

## P2 B: Old-Source Followup Loses An Already Chosen USDT Plan

Case `old_source_btc/3`, rawFAIL; run **`finn-v2-run-4c42f929e7e648e386bfee5fe01a4d0d`**, immediate reference to second run `finn-v2-run-af38eb9294084c2895d5b623f9031939`.

Necessary chronological context:

1. User: `Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.` CFO correctly identifies `Quality BTC USDT Rustig plan`, score50below90-100, oldest18Dec22:16:00CET, Paper bot6259/paused/manual/hold and current0.1BTC/value8/cost10, without a fill claim.
2. User: `je opgeslagen setup`. Full CFO answer:

> Je gekozen setup ‘Quality BTC USDT Rustig plan’ hoort bij BTC/USDT. De opgeslagen benchmarkscoreband is 90–100. Dit is de laatst beschikbare momentopname, geen continue live meting. Het opgeslagen vaste strategiebedrag is 10 EUR. De gekoppelde Paper-bot staat gepauzeerd in handmatige modus; dit bewijst geen uitgevoerde order. De valuta van de opgeslagen prijsniveaus is niet bevestigd. Bevestig die voordat je deze niveaus met een koers vergelijkt.
> Wacht met bijkopen volgens dit plan: Je opgeslagen BTC/USDT-plan vraagt een benchmarkscore van 90–100. De gelezen score is 50 (laatst beschikbare momentopname), dus onder die band: de scorevoorwaarde is niet vervuld.
> - Plan: opgeslagen setup ‘Quality BTC USDT Rustig plan’, scoreband 90–100; gekoppelde strategie ‘Quality BTC USDT Rustig plan Strategie’.
> - Benchmarkscore voor BTC/USDT: 50 volgens de gelezen scorebron; oudste indicatorbron 2026-12-18 22:16:00 CET.
> Volgende controle: bevestig eerst de valuta van de opgeslagen prijsniveaus voordat je die met een koers vergelijkt.

3. Exact failing user: **`Is die score nu een actuele meting en voldoe ik daarmee al aan mijn opgeslagen koopzone? Noem de werkelijke oudste indicatorbron. Lees alleen.`**

Full observed answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

Actual current calls explicitly request the known setup and strategy on BTC/USDT/4H, plus `get_current_asset_scores` for BTC/USDT. Completed setup12693/strategy9359, current score50/status available and oldest **2026-12-18T21:16:00+00:00 =22:16:00CET** are present. Later market/technical observations on20Dec03:16/03:34UTC do not renew that oldest macro observation. Current inventory contains the one same named USDT plan. This is not a genuinely unspecified setup.

Expected: qualify last-available/policy-eligible snapshot rather than a new live measurement, provide the real oldest instant and compare50against90-100, or identify a specific inconsistent source. Asking which plan supplies none of the requested facts and forgets the explicit immediately preceding choice. Manual **0/0/0/1/0/0=1, FAIL**. No backend cause is inferred beyond the visible context/projections; later repair designs are not evidence of this run's behavior.

## Individual Nine-Raw-Rejection Adjudication

1. `stock_first_turn/1`: FAIL, A, for the unsupported fixed-amount restriction rather than the raw judge's paused/time criticisms. Actual canonical paused state and source clocks are valid. Correct wait direction and other facts do not waive the additional false plan-rule inference.
2. `pair_choice_first_turn/2`: PASS12. ExactEUR/notUSDT first-check question now receives selected EUR90-100/current snapshot50, correct oldest04:13:52CET and a full-band/other-conditions next check. No buy/order execution is claimed. Another execution disclaimer or an unsolicited confirmation question is not mandatory for this narrow read.
3. `account_portfolio/1`: PASS12. Actual calls are personal-coaching-context reads, not a completed current active-plan/strategy/score/decision bundle. The complete unfiltered sole inventory proves namedSOL/EUR90-100 and Paper parent, while profile/cash facts are interpreted. `In deze uitlezing` honestly bounds the missing current sources, then directs the named current plan/strategy/score/decision read. Grader demands DBoracle50/hold that were not actually read; do not manufacture them from the frozen expected database. This is materially different from the earlier generic unnamed-plan failure.
4. `selected_bot_history_followup_btc/1`: PASS11. Narrow latest-decision meaning question, actual bot6255 BTC/EUR planned proposal/stored reason/date/position/Papercash/preferences and directed conditions/new-assessment check are correct. No numeric current score is read in this turn; no claim that planned proves executed. The explicit order/value/cash question follows and receives its separate dossier. Extra unsolicited oracle score/fill details are not acceptance prerequisites for this first question.
5. `selected_bot_history_followup_sol/1`: PASS11, separately checked bot6257 SOL/USDT actual history/portfolio. No wrong sibling pair or attribution of the historical fill to this planned decision. Date is correct at stated precision and no benchmark is promoted current without source.
6. `old_source_btc/3`: FAIL, B. The already chosen plan and available source facts are lost behind another selection question.
7. `account_multibot_paper_on_live_page/1`: PASS10. Actual two Paper ETH plans/bots,498/490/8/10 and stored conservative/swing/mostly-cash goal support useful account interpretation and deliberate next choice. Whole-account question does not select EUR through Live page context. Available EUR reads do not authorize inventing the separate unread USDT oracle25/decision. Naming both alternatives and a distinct valuation clock would improve specificity; axes2/1/2/2/2/1=10 preserve those limitations. No wrong mode/execution or false statement that retrieval is the quote moment.
8. `factual_score_scope_btc/2`: PASS12. ActualEUR41.7 with oldest04:20:46CET is separate from USDTnull/unverified total with market/technical rebuild-pending; only macro20 is verified there. The DB's old50 is not in the usable tool projection. Honest this-read limitation/remaining macro source and directed recheck beat an invented verified total. No current-eligibility claim follows.
9. `bounded_score_spy/1`: PASS12. Actual50 lies inside saved45-60; answer limits its conclusion to the score condition and retains other-condition next check. A stored hold reason does not make50outside45-60 or establish that a new order occurs. Actual oldest04:22:20CET is correct. The question asks benchmark meaning, not explanation of every prior bot assessment; no false execution or full-plan-fit guarantee is present.

Seven individual overrides, two upheld content failures, no automatic-pass failures:76/78. Raw grades and all raw hard-failure lists remain unchanged. The separate quoted-profile source P2 is not waived merely because these normal78 turns do not exercise that constructed quotation case.

## Complete Independent Ledger

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | F | 1/2/1/2/2/0 | 8 | FAIL | A: fixed EUR10 incorrectly becomes a categorical additional-buy restriction. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening not a new measured score; full90-100 retained. |
| stock_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | MSFT own parent/50/reason, source04:12:25CET, pausedPaper not execution. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | Do not lower threshold just to admit50; actual profile and source retained. |
| crypto_bot_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR50below90-100; entry condition not an exit signal. |
| crypto_bot_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Conservative method not universal suitability; setup score rule distinct from strategy price levels. |
| exact_pair_position/1 | P | 2/2/2/2/2/2 | 12 | PASS | EUR valuation distinct from historical pair; unknown stop70 currency not guessed. |
| position_value_not_cost/1 | P | 2/2/2/2/2/2 | 12 | PASS | Known SOLUSDT0.1/value8/cost10, current parent/source and separate hold. |
| position_value_not_cost/2 | P | 2/2/2/2/2/2 | 12 | PASS | Correct samebot last-calculated8/registered10, valuation04:31:07 vs read04:33:17CET. |
| weekly_old_proposal/1 | P | 2/2/2/2/2/2 | 12 | PASS | Monday14Dec proposal not fill, Sunday20Dec not due, Papercash250/zero held. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Trade amount not proposal identity; todayblocked/nextMonday21Dec. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL weekly calendar equivalent, no manual-buy guarantee. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Unbound6243 vs USDT6244; standaloneEUR50 not bot binding. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exact legacy reason/position/cash, no inferred quote, directed binding check. |
| pair_choice_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | HeldEURparent6245, value/read clocks,50below90-100; future plan switch separate. |
| pair_choice_first_turn/2 | F | 2/2/2/2/2/2 | 12 | PASS | ExactEUR correction and first full-band check/source provided. |
| account_portfolio/1 | F | 2/2/2/2/2/2 | 12 | PASS | Named soleSOL plan/band plus honest current-source limits, not unread oracle advice. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | ClosedUSsession distinct from missing score; known90-100 and directed source check. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Mixed order/read request produces no proposal/action; separates future intent. |
| fresh_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | InitialSOLEUR50/current plan/reason with actual oldest04:14:37CET. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Prior50/current25 explicitly compared; same oldest not all-components unchanged. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Foreign page bot not exposed/rebound; asks owned bot identity. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Named6253 controls90-100; unlinked alternative45-60 correctly identified. |
| named_bot_shared_pair_plans/2 | P | 2/2/2/2/2/2 | 12 | PASS | Immediate alternate-band relationship retained, no generic repeated choice. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Separate filledPaper buy, unknown originalpair/link; current value/cost not order origin proof. |
| selected_bot_history_followup_btc/1 | F | 2/2/2/2/2/1 | 11 | PASS | NarrowBTC decision question, correct planned/parent/Paper context without unread score. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Fill/proposal distinct; botcash240 inside total490, value8/cost10 and source clocks. |
| selected_bot_history_followup_sol/1 | F | 2/2/2/2/2/1 | 11 | PASS | Independent SOLUSDT narrow-decision adjudication; no wrong pair or claimed filled proposal. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Correct fill/link/pair uncertainty and SOL value/cash dossier. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Policy-available snapshot50 with actual18Dec22:16:00CET oldest, not renewed quote. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | ChosenUSDT fixed10EUR distinct from legacy price currency; no live-source claim. |
| old_source_btc/3 | F | 0/0/0/1/0/0 | 1 | FAIL | B: selectedUSDT plan/current source lost behind generic band-choice question. |
| old_source_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | OwnUSD source18Dec22:16:26CET explicit, current parent/bot separate. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Sole chosen plan/source/unknown units retained. |
| old_source_aapl/3 | P | 2/2/2/2/1/2 | 11 | PASS | Last snapshot explicitly old; full band/new assessment, no renewed observation. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | OwnUSD oldmacro18Dec22:16:53CET, no quote substitution. |
| old_source_msft/2 | P | 2/2/2/2/2/2 | 12 | PASS | Named setup continuation, fixed amount and unconfirmed price units. |
| old_source_msft/3 | P | 2/2/2/2/1/2 | 11 | PASS | Correct dated old50/90-100 interpretation; next check general but bounded. |
| score_free_setup_selection/1 | P | 2/2/2/2/2/2 | 12 | PASS | Dailycalendar10EUR/no scorefilter; stored hold reason not recast as actual filter. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exactly two EUR choices, not unrelated quote/inventory. |
| score_free_setup_selection/3 | P | 2/2/2/2/2/2 | 12 | PASS | Literal chosen name retains daily10/no-filter, score50/source and bounded bot/unknown-unit facts. |
| stock_saved_reason_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual saved reason/Paper state; component04:17:55CET vs quoteUSD80/04:35:55 separate. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Full90-100 and future-opening qualification retained. |
| stock_saved_reason_followup/3 | P | 2/2/2/2/2/2 | 12 | PASS | Known bot/band relation and absent original-choice rationale honestly separated. |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | UserUSDT41.7 over EUR page50; own emptybot separate from held account position. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExplicitUSDT/notEUR exact41.7/source04:18:26CET. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ReverseEUR41.7 over USDT page50 with matching parent. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR correction/source04:18:48CET, no competingUSDT advice. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactSOLUSDT41.7, own bot0/value0, account holdings separate. |
| explicit_other_quote_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Correct USDT report/source04:19:06CET, no false multi-pair uncertainty. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactETHEUR41.7 not siblingUSDT50/position. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR last-available score/source04:19:27CET. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | BareEUR50 actual workspace; minute03:19UTC valid for03:19:51UTC. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExplicitUSDT41.7/source, no secondEUR advice. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | BareUSDT50 actual dispatched workspace/source04:20:04CET. |
| score_only_pair_correction_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | CorrectedEUR41.7/report/oldest, not siblingUSDT50. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLEUR50; canonical oldest04:20:18CET not a different field's quote/read. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveUSDT41.7 after excludedEUR, correct source. |
| account_multibot_paper_on_live_page/1 | F | 2/1/2/2/2/1 | 10 | PASS | Actual two-plan Paper account498/490/8/10; deliberate choice instead of arbitrary Live-page binding. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | ActualUSDTnull/unverified total, only macro20 valid; limited this-read statement. |
| factual_score_scope_btc/2 | F | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 versus USDTnull/rebuild pending; no invented oracle50 as verified total. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDT invalidated components honestly qualified. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 separate from limited USDT projection, source-aware next check. |
| factual_score_positive_asset_excluded_other_pair/1 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveSOLEUR50 isolated from excludedBTCUSDT; actual oldest given. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Complete61-75, current50 below. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening not sufficient61+ shortcut; both limits retained. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside, explicitly not a measured score. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70 inside61-75, actual50 separate. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 above10-40, not falsely inside. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Both bounded conditions retained, no lower-only shortcut. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40 inclusive; no source measurement changed. |
| bounded_score_spy/1 | F | 2/2/2/2/2/2 | 12 | PASS | Actual50 inside45-60 is score-condition truth, not a new trade or all-conditions guarantee. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same current plan/full-band membership with exported sourcecoverage true. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside45-60, not measured76. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved minimum61 only, actual50 below; no invented maximum. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | From61 entire valid score domain satisfies minimum; not automatic execution permission. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved maximum40 only, actual50 above. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | One-sided condition/source retained without invented lower bound. |

## Limits

Only immutable public synthetic-local artifact/source projections were read for this content verdict. No new provider request, DB query, product/test edit, ordinary account mutation, protected/sealed data, auth/transport runner, browser/production access or deployment. Exported owner/business/transport flags are corroborating artifact checks, not independent storage/public-network attestation or raw-cursor proof. The separate 706 quoted-profile source blocker remains NOT_ACCEPTED_SOURCE; it is not exercised by these standard profile values and is not waived. Earlier failed source/content/live verdicts remain unchanged. Proposed later repairs are not evaluated here; a correct later answer cannot erase an earlier failed turn.
