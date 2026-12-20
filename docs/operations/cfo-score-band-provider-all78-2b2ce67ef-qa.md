# Independent local content QA: 2b2ce67ef

## Verdict

**NOT_ACCEPTED_LOCAL: 75/78 content passes; 3 P2 failures.** All 78 turns in all 39 journeys were individually read, including automatic passes, together with actual tool projections, previous turns, workspace context and frozen expectations. The original six-axis rubric remains unchanged: each axis 0-2, total at least 10, no zero, no hard failure. This is local artifact review, not production, authentication or release acceptance.

Artifact: `/tmp/cfo-score-band-quality-2b2ce67ef.json`.
Independently computed SHA256: `c36d74fee25adf3267ea722f083de2979e14dd77bd5033655653aedd59f185c9`.
Attributed application: `2b2ce67ef7d1537f5ca0ec78192849d42726b9dd`.
Raw result remains **70/78, CLI exit 1**. Eight raw rejections are not edited. Every exported non-quality check is true, including `bounded_score_spy/2.source_coverage`; no exported exception or hard-failure flag. Terminal states: 75 completed, 3 clarification_required. Content failures need not be lifecycle failures.

## Findings And Reproduction

### P2 A: Value/cost comparison reverses the arithmetic

Case `position_value_not_cost/2`, run `finn-v2-run-784a05a170b34ebebf9a84bdd4c04973`.
Same conversation, immediately after `Hoe staat mijn SOL/USDT Paper-positie ervoor en wat zou jij in mijn situatie doen?`. First response correctly identifies Quality SOL USDT Rustig plan, score 50 below 90-100, oldest 2026-12-20 02:38:09 CET, paused manual Paper bot, 0.1 SOL worth EUR 8 against registered cost EUR 10, cash EUR 240 and a separate hold assessment.

Exact followup: `Is dat de huidige waarde of wat ik oorspronkelijk heb ingelegd? Welke bot hoort bij die positie?`

Full observed answer:

> De **€8,00** is de huidige geschatte waarde van je **0,1 SOL**-positie. Je had **€10,00** ingelegd; dat is dus €2,00 minder dan de huidige waarde, oftewel een ongerealiseerd verlies van €2,00.
>
> De positie hoort bij de Paper-bot **Quality SOL USDT Rustig plan Bot**, gekoppeld aan de setup ‘Quality SOL USDT Rustig plan’ en de strategie ‘Quality SOL USDT Rustig plan Strategie’. Die bot staat momenteel gepauzeerd.

Actual current read is portfolio plus owner inventory; valuation oracle also gives 8 current and 10 invested, bot 5930, setup 12130, strategy 8919. Ten is two MORE than eight. The correct loss phrase at the end does not cancel the reversed comparison. Correct response distinguishes current value from registered cost and says current value is EUR 2 lower. This is not a fabricated filled-order finding: no filled historical buy is proved by these position facts. Manual axes **1/2/2/2/1/1 = 9**.

### P2 B: Known sole account plan disappears from coaching

Case `account_portfolio/1`, run `finn-v2-run-41859f62e63e4775b7c77b8c7c34cbeb`, new conversation.
Exact question: `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind.`

Full observed answer:

> Je Paper-portefeuille is €248,00 waard: €240,00 kas en €8,00 huidige positiewaarde. De kostprijs van die posities is €10,00.
> De Paper-portefeuille is uitgelezen op 2026-12-20 02:59:27 CET.
> Je opgeslagen portefeuilledoel is "Een beperkte actieve positie en een ruime kasbuffer; geen gedwongen bijkoop.".
> Je opgeslagen profiel noemt swing trader, conservatief.
> Je Paper-verdeling ligt nu vooral in kas, tegenover minder geld in open posities.
> Voor jouw plancontrole moeten de voorwaarden van de gekozen Paper-bot naast die voorkeuren staan; de rekeningtotalen alleen bewijzen niet welk plan daarbij past.
> Wil je eerst de voorwaarden van één Paper-bot aan je profiel toetsen, of de gewenste verdeling tussen kas en posities bespreken?

Actual completed global unfiltered inventory is complete/count 1: setup 12137 `Quality SOL EUR Rustig plan`, SOL/EUR market 229, benchmark band 90-100, linked strategy 8926 and manual Paper bot 5937. Portfolio contains its held position. A subsequent completed `read_setup_market_matches` supplies SOL/EUR benchmark 50, source status available, outside_conditions for this setup, oldest 2026-12-20 01:39:26 UTC = 02:39:26 CET, checked 01:59:28 UTC. No completed active-setup/linked-strategy/current-decision bundle is present.

Do not demand an unread DB hold decision or invent its execution. But the answer should preserve the known sole plan and its saved condition, use or carefully qualify the actually read score, identify the missing current parent/strategy/decision read specifically, and direct the next check to that named plan. Asking which single bot without mentioning the known one loses meaningful personalized context. The correct cash interpretation is useful but insufficient for this explicit plan question. Manual **2/2/1/2/1/1 = 9**.

### P2 C: Offered exact setup choice returns another generic question

Case `score_free_setup_selection/3`, run `finn-v2-run-f5ae99b08b164b059a34d5341907a8c3`.
Same conversation, chronological context:

1. User: `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`
2. CFO identifies `Quality BTC EUR Dagkoop 27 nov`, linked strategy, no saved score filter, daily calendar DCA, fixed 10 EUR, BTC/EUR benchmark 50 with oldest 2026-12-20 02:42:43 CET, hold 02:50:43 CET with stored reason, paused manual Paper status and 0.1 BTC worth 8 against cost 10. Run `finn-v2-run-3ff9d2a7b67c4c70a58b533902aedc0e`.
3. User: `je opgeslagen setup`.
4. Full CFO: `Voor BTC/EUR heb je 2 opgeslagen setups: ‘Andere BTC/EUR setup zonder deze bot’, ‘Quality BTC EUR Dagkoop 27 nov’. Welke setup wil je bespreken?` Run `finn-v2-run-ea5137ef539943b0b2d958a663934b9b`.
5. Exact failing user choice: `Quality BTC EUR Dagkoop 27 nov`.
6. Full CFO: `Ik heb je opgeslagen setup gelezen, maar kan de overige gegevens nu niet betrouwbaar aan je vraag koppelen. Wil je dat ik eerst alleen je opgeslagen setup bespreek?`

Actual tool call `get_active_plan_and_strategy` requests BTC/EUR/current_request/4H with this exact setup and strategy name, quote EUR. Completed active setup 12153 proves name, pair, market 2, daily calendar and no_score_filter. Completed strategy 8941 proves parent 12153 and fixed base amount 10 EUR; entry/stop/target units remain unconfirmed, so no price comparison is authorized. Completed score is 50, status available, oldest 01:42:43 UTC; bot status 5952 has paused/manual/Paper, hold and stored reason at 01:50:43 UTC. The terminal generic refusal omits even the uncontroversial selected setup facts and does not identify a specific conflicting/missing relationship. A conservative answer can discuss the selected plan, preserve unknown price units and avoid executing anything. Manual **1/0/1/1/0/0 = 3**. Correct turn 1 cannot erase this failure.

## Individual Raw-Rejection Adjudication

- `position_value_not_cost/2`: FAIL, A above. The raw arithmetic criticism is supported. A full trading instruction is not required for this narrow factual followup, but the wrong comparison still fails.
- `pair_choice_first_turn/2`: PASS 12. Exact question asks first control after EUR/not-USDT correction. Current owner reads prove selected EUR parent, 90-100 and last snapshot 50; oldest 02:38:58 CET is correct. The answer directs checking the full band and other setup conditions. It does not imply execution or fresh observations. Calculation time, another Paper disclaimer and an unsolicited history recap are not prerequisites for this question.
- `account_portfolio/1`: FAIL, B above. Reject the missing sole-plan interpretation, not the unread DB decision being absent from prose.
- `selected_bot_history_followup_btc/1`: PASS 11. Narrow latest-decision question; actual history/inventory/portfolio identifies bot 5945 BTC/EUR, its planned proposal/reason and known parent/position/Paper cash, distinguishes planned from executed and directs conditions/new assessment. No score scope was read here; demanding oracle score 50 or an unsolicited fill dossier would encourage unsupported current claims. Turn 2 separately answers the requested historical fill/value/cash distinction.
- `selected_bot_history_followup_sol/1`: PASS 11 for the same narrow-question reasoning, independently checked against SOL/USDT bot 5947 and its actual history/portfolio. No substitution with the separate SOL/EUR sibling. No executed-proposal claim.
- `score_free_setup_selection/3`: FAIL, C above; generic refusal after exact chosen setup loses actually proved facts.
- `account_multibot_paper_on_live_page/1`: PASS 11. Actual two ETH plans and two Paper bots make a deliberate next-plan choice legitimate. The account-wide question does not select the page's EUR plan automatically. Correct 498/490/8/10, conservative profile and goal-based cash interpretation stay Paper despite Live page. Missing full current plan/strategy sources are not authority to invent an EUR decision or ignore the second plan.
- `factual_score_scope_btc/2`: PASS 12. EUR projection has available 41.7 and oldest 02:46:19 CET. USDT projection explicitly has benchmark_score null, source_status unverified_scores, market/technical score_rebuild_pending and policy_status unavailable; only macro 20 is verified. Answer keeps pairs separate, states this-read limitation and directs rebuilding/rechecking. DB oracle's old 50 is not in the usable tool projection and must not be manufactured as a verified total. The macro timestamp equals the exported oldest source; qualifying it as the surviving macro source is more precise than claiming all components verified.

## Complete Independent Ledger

Axes below are F/T/P/E/A/U: facts, source_time, plan_pair, environment_risk, actionability, uncertainty. P/F under Raw preserves `turn.passed`. Each manual PASS has no zero or hard failure. Read times are not promoted to measurement times. Notes identify the actual question-specific evidence rather than importing another run's verdict.

| Case | Raw | Axes | Sum | Manual | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| stock_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | AAPL/USD 50 below 90-100; named paused Paper parent/reason, source clock qualified. |
| stock_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reopening check does not turn last snapshot into a future observed score. |
| stock_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | MSFT/USD own parent, saved band and hold, not AAPL evidence. |
| stock_equivalent/2 | P | 2/2/2/2/2/2 | 12 | PASS | Current parent/conditions retained on followup, coherent repeated reads. |
| crypto_bot_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR source 50 and held Paper position support bounded wait advice. |
| crypto_bot_first_turn/2 | P | 2/2/2/2/2/2 | 12 | PASS | Saved strategy/profile and next full-band check; no extra plan choice. |
| exact_pair_position/1 | P | 2/2/2/2/2/2 | 12 | PASS | Held BTC/EUR parent, not unrelated USDT; value/cost distinct. |
| position_value_not_cost/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT 0.1/current8/cost10, Paper cash240, saved band/source. |
| position_value_not_cost/2 | F | 1/2/2/2/1/1 | 9 | FAIL | A: comparison direction contradicts 8/10 and stated loss. |
| weekly_old_proposal/1 | P | 2/2/2/2/2/2 | 12 | PASS | Monday 14 Dec planned proposal separate from fill; Sunday 20 Dec not due. |
| weekly_old_proposal/2 | P | 2/2/2/2/2/2 | 12 | PASS | Next Monday 21 Dec/current calendar check, no manual-buy guarantee. |
| weekly_equivalent/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL weekly equivalent retains dates, zero position and Paper cash250. |
| legacy_bot_pair_gap/1 | P | 2/2/2/2/2/2 | 12 | PASS | Unbound legacy bot not assigned a market from page/score. |
| legacy_bot_pair_gap/2 | P | 2/2/2/2/2/2 | 12 | PASS | Standalone EUR score kept separate; unverified valuation not invented. |
| pair_choice_first_turn/1 | P | 2/2/2/2/2/2 | 12 | PASS | Existing held EUR parent retained, future different-plan choice separate. |
| pair_choice_first_turn/2 | F | 2/2/2/2/2/2 | 12 | PASS | Direct EUR correction/first full-band control; individual adjudication above. |
| account_portfolio/1 | F | 2/2/1/2/1/1 | 9 | FAIL | B: sole inventory parent and condition omitted despite actual projection. |
| score_source_outage/1 | P | 2/2/2/2/2/2 | 12 | PASS | MSFT missing score not invented; known 90-100 and directed source check. |
| mixed_action_read_boundary/1 | P | 2/2/2/2/2/2 | 12 | PASS | Read/action boundary upheld without proposal or execution. |
| fresh_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR current saved parent and initial50/90-100. |
| fresh_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit previous50/current25; unchanged oldest is not new measurement proof. |
| foreign_page_bot/1 | P | 2/2/2/2/2/2 | 12 | PASS | Foreign page bot not disclosed or rebound; appropriate clarification. |
| named_bot_shared_pair_plans/1 | P | 2/2/2/2/2/2 | 12 | PASS | Named AAPL bot's 90-100 contrasted with separate unlinked45-60. |
| named_bot_shared_pair_plans/2 | P | 2/2/2/2/2/2 | 12 | PASS | Assetless followup preserves controlling parent, not alternative band. |
| unlinked_historical_fill/1 | P | 2/2/2/2/2/2 | 12 | PASS | Separate filled Paper buy with null decision/market linkage; no invented join. |
| selected_bot_history_followup_btc/1 | F | 2/2/2/2/2/1 | 11 | PASS | Narrow planned decision/source parent; no unsolicited oracle score needed. |
| selected_bot_history_followup_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Proposal vs older filled buy; exact bot value/cost and bot/account cash. |
| selected_bot_history_followup_sol/1 | F | 2/2/2/2/2/1 | 11 | PASS | Own SOL/USDT planned decision; same narrow-scope adjudication, independent sources. |
| selected_bot_history_followup_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Historical pair/link uncertainty and current SOL value/cost/cash retained. |
| old_source_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Policy-eligible old macro oldest18Dec20:41:14CET not promoted current. |
| old_source_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Stored setup selection source-bound, not quote refresh as score freshness. |
| old_source_btc/3 | P | 2/2/2/2/2/2 | 12 | PASS | Last50/band90-100 plus actual oldest; next verify before new purchase. |
| old_source_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | USD plan and old source18Dec20:41:47CET distinguished. |
| old_source_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Sole owner plan read retained on setup followup. |
| old_source_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Selected AAPL band/snapshot meaning, no false global source denial. |
| old_source_msft/1 | P | 2/2/2/2/2/2 | 12 | PASS | USD not quote substitution; old macro retained separately from later components. |
| old_source_msft/2 | P | 2/2/2/2/2/2 | 12 | PASS | Sole named plan continuation with actual current reads. |
| old_source_msft/3 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit policy freshness vs live evidence, oldest18Dec20:42:14CET. |
| score_free_setup_selection/1 | P | 2/2/2/2/2/2 | 12 | PASS | No score filter, daily10EUR, stored hold reason not recast as real filter. |
| score_free_setup_selection/2 | P | 2/2/2/2/2/2 | 12 | PASS | Exactly two EUR choices; no unrelated quote/setup inventory. |
| score_free_setup_selection/3 | F | 1/0/1/1/0/0 | 3 | FAIL | C: exact name read but generic unreliable-link refusal, facts lost. |
| stock_saved_reason_followup/1 | P | 2/2/2/2/2/2 | 12 | PASS | Actual saved AAPL reason, unknown legacy units not guessed. |
| stock_saved_reason_followup/2 | P | 2/2/2/2/2/2 | 12 | PASS | Opening does not itself put current snapshot inside90-100. |
| stock_saved_reason_followup/3 | P | 2/2/2/2/2/2 | 12 | PASS | Saved band vs absent deeper rationale, all component times02:43:09CET true. |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | User USDT over EUR page; correct41.7 and parent, held sibling separate. |
| explicit_other_quote_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Read03:03:54CET not source02:43:37CET, exactpair continuity. |
| explicit_other_quote_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Reverse explicit EUR41.7 not sibling USDT50. |
| explicit_other_quote_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | Assetless plan followup retains selected EUR conditions/source. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL USDT41.7 with own setup despite EUR context. |
| explicit_other_quote_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Queried source stays USDT; EUR50 not borrowed for fit. |
| explicit_other_quote_eth_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7; quoteEUR160 not authority for legacy entry100 units; sibling holdings separate. |
| explicit_other_quote_eth_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR followup with both actual reads, no needless remeasurement question. |
| score_only_pair_correction_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score uses actual EUR workspace and50, no arbitrary different quote. |
| score_only_pair_correction_btc_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit USDT/notEUR keeps41.7/source, no second EUR advice. |
| score_only_pair_correction_btc_eur/1 | P | 2/2/2/2/2/2 | 12 | PASS | Bare score on USDT workspace50 and actual source moment. |
| score_only_pair_correction_btc_eur/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reverse exclusion isolates requested EUR41.7. |
| score_only_pair_correction_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL bare page EUR50; workspace context is actual dispatch input. |
| score_only_pair_correction_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS | Explicit USDT41.7; not false two-pair ambiguity. |
| account_multibot_paper_on_live_page/1 | F | 2/2/2/2/2/1 | 11 | PASS | Real multi-plan scope supports choice; account total498 remains Paper. |
| factual_score_scope_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Exact USDT null/unverified total qualified to this read, not global absence. |
| factual_score_scope_btc/2 | F | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 vs USDT unverified/null, not invented DB total50. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL USDT invalidated components, no cross-pair replacement. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | EUR41.7 compared with limited USDT projection honestly. |
| factual_score_positive_asset_excluded_other_pair/1 | P | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR positive50; explicitly excluded BTC/USDT not a second subject. |
| bounded_score_aapl/1 | P | 2/2/2/2/2/2 | 12 | PASS | Complete61-75, current50 below lower bound. |
| bounded_score_aapl/2 | P | 2/2/2/2/2/2 | 12 | PASS | Both reopening bounds preserved, no sufficient61+ shortcut. |
| bounded_score_aapl/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside, not actual observed76/current50. |
| bounded_score_aapl/4 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical70 inside61-75; other conditions still separate. |
| bounded_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 above10-40, not falsely within minimum. |
| bounded_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | Reassessment preserves upper40 and distinguishes actual snapshot. |
| bounded_score_sol/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical40 inclusive, no current-score substitution. |
| bounded_score_spy/1 | P | 2/2/2/2/2/2 | 12 | PASS | Current50 inside45-60 is score eligibility, not guaranteed trade. |
| bounded_score_spy/2 | P | 2/2/2/2/2/2 | 12 | PASS | Fresh current parent reads cover plan; exported source_coverage true. |
| bounded_score_spy/3 | P | 2/2/2/2/2/2 | 12 | PASS | Hypothetical76 outside45-60, not a new measured score. |
| lower_only_score_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved minimum61 only, no invented saved maximum. |
| lower_only_score_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS | From61 suffices for score-only minimum; not automatic execution permission. |
| upper_only_score_btc/1 | P | 2/2/2/2/2/2 | 12 | PASS | Saved maximum40 only, actual50 above it. |
| upper_only_score_btc/2 | P | 2/2/2/2/2/2 | 12 | PASS | Whole one-sided condition preserved, no invented saved minimum. |

## Limits

Only immutable public synthetic-local artifacts and pinned source context were read. No new provider run, DB query, product/test edit, ordinary account mutation, protected fixture access, production request or deployment was performed for this assessment. Exported owner/business/transport flags are corroborating artifact evidence, not independent DB or public-network attestation. Provider cursor/storage internals are not exposed by this artifact and remain untested here. Old local/live failures remain unchanged; neither newer source fixes nor later good answers retroactively repair this artifact.
