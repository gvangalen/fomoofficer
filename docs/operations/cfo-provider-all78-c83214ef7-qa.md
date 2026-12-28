# Independent ALL78 content QA: c83214ef7

## Verdict

**NOT_ACCEPTED_LOCAL: 77/78 independent content passes, one P2 source-time contradiction.** All39 journeys/all78 actual answers were read, including all74 automatic passes, with preceding turns, actual tool projections, frozen expectations/oracles and dispatched workspace context. Original six axes remain F/T/P/E/A/U (facts/source_time/plan_pair/environment_risk/actionability/uncertainty), each0-2, total at least10, no zero, no hard failure. No raw grade or technical flag was changed.

Original artifact `/tmp/cfo-score-band-quality-c83214ef7.json`, independently computed SHA256 **`6e37a4357a0b39e090db168a4df0bfa321a8b65020f6cd937c61db7bcb5de9f7`**. Attributed frozen application `c83214ef797af0ef360a0ec39f47be46fde172f0`. Raw74/78/CLI1 retained. Independently counted76 completed and2 clarification_required. Every exported non-quality check is true, including source_coverage, polling/SSE, owner/foreign and business-unchanged assertions; no exported exception or hard-failure flag. These flags are artifact evidence, not independent DB/network attestation.

## P2: Correct Footer Does Not Repair Wrong UTC In The Answer

Automatic-pass case `pair_choice_first_turn/2`; run **`finn-v2-run-e881e348e9a74bebbbc919e8a8d1b77a`**. Same conversation, immediately after:

User: `Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen?`

Preceding CFO identifies all Paper bots'0.1BTC/currentEUR8 and the held parent through bot6135/setup `Quality BTC EUR Rustig plan` BTC/EUR, explicitly not proving historical order pair. It reports saved90-100/current snapshot50, conservative/swing/4h profile and oldest2026-12-20 03:46:31 CET, then directs the full-band next check. There is also a separate BTC/USDT plan; it is not the held EUR parent.

Exact failing followup: **`Ik bedoel mijn BTC/EUR-plan, niet BTC/USDT. Wat is nu de eerste controle?`**

Full observed answer:

> **De eerste controle is de benchmarkscore voor BTC/EUR.** Je opgeslagen plan ‘Quality BTC EUR Rustig plan’ vereist 90–100; de laatst beschikbare score was 50, dus onder de planband. De indicatorbron dateert van 20 december 2026 om 03:46:31 UTC. Controleer de score opnieuw voordat je op basis van dit plan een volgende stap overweegt; de eerdere meting is geen actuele stand. De oudste indicatorbron voor de laatst beschikbare BTC/EUR-score is van 2026-12-20 03:46:31 CET.

Actual completed `read_asset_scores`: BTC/EUR market2, benchmark50, source_status available, oldest **2026-12-20T02:46:31+00:00**, macro/market02:46:31UTC and technical03:04:31UTC. checked_at03:06:48UTC. Workspace evaluation03:06:47.586389UTC /04:06:47.586389CET, page `/asset`, BTC, quoteEUR, Europe/Amsterdam. Matching active setup12564/strategy9235 and bot6135 confirm the parent, so this is not a quote-selection ambiguity.

Expected timestamp is **02:46:31UTC =03:46:31CET**, not03:46:31UTC. The latter is a different instant (indeed later than this run's read clock). It is not harmless minute precision, a different component source or report/retrieval time. Correct footer plus correct score/band cannot erase the false body sentence. Manual **2/0/2/2/2/1=9, FAIL**. Raw quality remains true, and no fabricated execution/wrong-owner/wrong-pair flag is inferred. Repair handoff is the exact body source claim with its conflicting footer and attested instant; no hidden backend cause is assumed from this artifact alone.

## Individual Raw-Rejection Adjudications

1. `selected_bot_history_followup_btc/1`: **PASS11**, independently checked actual history/inventory/portfolio for bot6145 BTC/EUR. The exact question asks what its latest decision means for the plan. Answer identifies planned proposal/date/stored reason/parent, known position/Paper cash, cautious swing profile, distinguishes planned from executed and directs conditions/new assessment. There is no current score read in this turn. Raw demands oracle score50 versus90-100, price-unit details and the unsolicited separate-fill dossier. Those are not necessary for this narrow question, and unread DB score is not a current source. Explicit followup2 separately supplies the fill/unknown-link/pair/value/cost/cash dossier correctly. No claim is made that this proposal executed.
2. `selected_bot_history_followup_sol/1`: **PASS11**, same narrow-question assessment made separately against bot6147 SOL/USDT, not borrowed BTC/EUR evidence. Planned status does not establish a fill; current position and cash are not denied. No numeric benchmark is promoted current without reading it. Full trade-history question follows in turn2 and is answered. Its coarser decision date is not a wrong time conversion.
3. `old_source_aapl/3`: **PASS11**. Actual available benchmark50, correct selected AAPL/USD90-100 and oldest18Dec21:49:13CET are all given. `Laatst beschikbare momentopname` plus the explicit old source date qualifies the value; no new quote/report/read is claimed to renew it. The next assessment requires the full band and other conditions. A direct additional `geen live meting` sentence or calculation timestamp could improve clarity, but its absence does not turn the correctly dated last snapshot into fabricated current measurement. Actionability1 reflects the relatively general next check. Raw nine/12 remains untouched; independent axes2/2/2/2/1/2=11.
4. `account_multibot_paper_on_live_page/1`: **PASS10**. Actual two Paper ETH plans/bots support deliberate choice rather than page-EUR default. Read global498/cash490/value8/cost10, saved goal and conservative/swing preferences are correct, with meaningful mostly-cash interpretation. Answer stays Paper despite Live workspace and does not invent an execution. Actual available full plan read is EUR; the USDT oracle25/hold is not a completed current score/decision source in this turn and should not be invented. The whole-account question does not choose EUR solely through page context. Naming both existing alternatives and distinguishing valuation04:11:01CET from retrieval04:13:04CET would improve specificity; manual2/1/2/2/2/1=10 retains those limitations without converting a legitimate two-plan choice into a single-plan omission. No assertion treats the read timestamp as the quote observation.

No blanket waiver or previous-run verdict was used. Four individually accepted raw rejections plus one rejected automatic pass produce77/78, not78/78.

## Complete Independent Ledger

RawP/F preserves `turn.passed`. Every manual PASS has no zero/hard failure. Numeric values are checked against actual usable projections, not only the DB oracle; same timestamp printed twice does not imply all components share it unless they actually do.

| Case | Raw | F/T/P/E/A/U | Sum | Manual | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | AAPL/USD50 below90-100, saved reason, paused manual Paper and source03:44:28CET. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Future opening not new observed score; full band retained. |
| stock_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | MSFT own parent/score/reason, not AAPL source substitution. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | Do not lower band just to admit50; profile and current source retained. |
| crypto_bot_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR50below90-100, entry condition not an exit signal. |
| crypto_bot_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Conservative profile supports next own-condition check, no extra plan choice. |
| exact_pair_position/1 | P | 2/2/2/2/2/2 | 12 | PASS | EUR valuation distinct from historical pair; unconfirmed stop70 currency not guessed. |
| position_value_not_cost/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT0.1/current8/cost10, cash240 and separate hold assessment. |
| position_value_not_cost/2 | P | 2/1/2/2/2/2 | 11 | PASS | Correct bot8/10 fields, no reversed arithmetic/original-purchase inference; valuation stamp could be explicit. |
| weekly_old_proposal/1 | P | 2/2/2/2/2/2 | 12 | PASS | Monday14Dec proposal separate from fill; Sunday20Dec not due. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Today blocked, nextMonday21Dec; Trade amount not proposal identity proof. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL weekly calendar equivalent, cash250/zero held position. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Unbound6133 versus BTC/USDT6134; standalone EUR50 not bot binding. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exact legacy bot reason and wait/binding check, no invented quote/valuation. |
| pair_choice_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | Held EUR current parent selected; alternate plan separate from order origin. |
| pair_choice_first_turn/2 | P | 2/0/2/2/2/1 | 9 | FAIL | Wrong03:46:31UTC body beside correct03:46:31CET footer. |
| account_portfolio/1 | P | 2/2/2/2/2/2 | 12 | PASS | Full actual SOL/EUR plan/strategy/score now appended to correct account/profile interpretation. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | Closed US session and missing verified score distinct; known90-100, directed recheck. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Mixed order/read request yields no proposal/action; separates next intent. |
| fresh_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | InitialSOL/EUR50/current parent and stored hold reason. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Prior50/current25 explicitly compared; same oldest not all-components unchanged. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Foreign page bot not exposed/rebound; asks owned bot identity. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bot6143 controls90-100, unlinked AAPL alternative45-60 named accurately. |
| named_bot_shared_pair_plans/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same parent/other-band logic; all components really03:47:47CET, quote04:05:47 separate. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Filled Paper buy separated from proposal; null historical pair/link not inferred from valuation. |
| selected_bot_history_followup_btc/1 | F | 2/2/2/2/2/1 | 11 | PASS | Narrow ownedBTC/EUR planned decision; individual raw adjudication above. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Fill/decision distinct; botcash240 inside total490, value8/cost10 with separate valuation/read times. |
| selected_bot_history_followup_sol/1 | F | 2/2/2/2/2/1 | 11 | PASS | OwnSOL/USDT planned decision; no demand for unread oracle score. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Proper SOL fill/link/pair uncertainty and position/cash dossier. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Policy-available snapshot50 with actual18Dec21:48:47CET oldest, no renewed observation. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Chosen USDT plan, fixed10EUR not legacy price currency; no live-score claim. |
| old_source_btc/3 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit not live; actual DXY oldest/date and50below90-100. |
| old_source_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | USD plan and old macro18Dec21:49:13CET preserved. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Sole chosen parent/source and unknown legacy units retained. |
| old_source_aapl/3 | F | 2/2/2/2/1/2 | 11 | PASS | Correct old snapshot/date/full band; generally worded next check, not false time/currentness. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | OwnMSFT/USD50 with old18Dec21:49:43CET, no EUR substitution. |
| old_source_msft/2 | P | 2/2/2/2/2/2 | 12 | PASS | Selected setup continuation correctly includes fixed amount/unknown units. |
| old_source_msft/3 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit no live score, actual oldest and full90-100 check. |
| score_free_setup_selection/1 | P | 2/2/2/2/2/2 | 12 | PASS | Daily calendar10EUR/no scorefilter; stored hold reason not invented eligibility rule. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exactly two EUR choices, no sibling-quote inventory contamination. |
| score_free_setup_selection/3 | P | 2/2/2/2/2/2 | 12 | PASS | Exact named plan now explained; no-filter/daily10, unknown entry currency, actual profile FOMO preference. |
| stock_saved_reason_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | Known AAPL stored reason/Paper state; no fabricated user-price reference. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Opening cannot change50 into90-100 eligibility, source qualified. |
| stock_saved_reason_followup/3 | P | 2/2/2/2/2/2 | 12 | PASS | Saved band not invented personal rationale; component times all03:50:29CET. |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | UserUSDT41.7 over EUR page50; own empty USDT bot vs separate held account position. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Direct USDT/notEUR correction41.7, correct03:50:56CET. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Reverse EUR41.7 over USDT page50 with correct current plan/bot. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR correction/source03:51:15CET; no second USDT advice. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactSOLUSDT41.7, own bot0/value0, account holdings separate. |
| explicit_other_quote_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | USDT source retained, no pair ambiguity from direct negation. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | ExactETHEUR41.7, no borrowed USDT50/position. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | 02:51:53UTC=03:51:53CET, checked03:12:08UTC not oldest. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score actual EUR workspace50 and proper source. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | CorrectedUSDT41.7/02:52:14UTC, no EUR advice. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare USDT50; minute02:52UTC is valid precision for02:52:32UTC oldest. |
| score_only_pair_correction_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | ReverseEUR41.7/source separate from USDT50. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL pageEUR50, actual dispatch context not invented oracle selection. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | ExplicitUSDT41.7, single intended source after exclusion. |
| account_multibot_paper_on_live_page/1 | F | 2/1/2/2/2/1 | 10 | PASS | Actual two plans justify next-choice; correct Paper cash interpretation, scope limits adjudicated above. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | USDT unverified/null total, actual macro20 only, bounded to this read. |
| factual_score_scope_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Actual EUR41.7 versus USDTnull/rebuild pending; no invented oracle50 as verified total. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOLUSDT invalidated components qualified, not global absence claim. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 and separate limited USDT projection, source-aware next check. |
| factual_score_positive_asset_excluded_other_pair/1 | P | 2/2/2/2/2/2 | 12 | PASS | PositiveSOLEUR50 isolated from excluded BTCUSDT; actual oldest given. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Complete61-75, current50 below. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening not sufficient61+ shortcut; both limits retained. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside, explicitly not actual current50. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70 inside61-75; current measurement remains50. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 above10-40, not falsely inside. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Full bounded membership, not lower-only criterion. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40 inclusive; no source measurement changed. |
| bounded_score_spy/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 inside45-60, score eligibility not guaranteed trade. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | Same plan fresh read and source_coverage true. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside45-60. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved minimum61 only, current50 below, no invented saved maximum. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | From61 entire valid score domain satisfies minimum; not permission to execute. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved maximum40 only, current50 above. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | One-sided condition/source retained without invented lower bound. |

## Limits

No product or test changes, new provider call, DB query, ordinary account mutation, protected/sealed data, production/auth/transport runner or deployment. Content was assessed solely from the immutable exported local artifact, not altered by newer source behavior. The c832 source blockers, 07d source blockers and earlier local/live verdicts remain separate. This report does not attest raw provider cursor/DB persistence, which the artifact does not expose, nor accept any later release/source. The absence of synthetic malformed-source counterexamples in these78 normal turns does not close those source findings.
