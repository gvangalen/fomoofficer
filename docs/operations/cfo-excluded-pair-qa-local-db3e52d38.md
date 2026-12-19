# Independent local content QA - db3e52d38

## Terminal Verdict

**ACCEPTED_LOCAL: 58/58 reviewed turns satisfy the unchanged content threshold.** No P0/P1/P2 or semantic hard failure found in this artifact. One P3 wording issue remains below. This is local artifact acceptance, not live acceptance or full release approval.

- Application source assigned: `db3e52d38f70ff134cbc356cc1b6798077acbb8b`.
- Artifact: `/tmp/cfo-excluded-pair-quality-db3e52d38.json`.
- Independently verified SHA256: `c85057a476ab13b2e85feea00e33d8dedfb7765b870610ce8803d03dd5e9776b`.
- Coverage: all 30 journeys / 58 actual answers, their questions/prior turns, frozen expectations, relevant current tool projections and recorded workspace context. Automatic passes were reviewed too.
- Raw result remains **55/58**, `passed=false`, CLI exit1 as supplied; no raw judgment, answer, threshold or artifact was edited. Three individual manual adjudications follow.
- Artifact checks independently inspected: no false non-quality turn check, no exception, no recorded hard failure. These are recorded local execution results, not an independent rerun or process/source attestation.
- Rubric: F=facts, T=source_time, P=plan_pair, E=environment_risk, A=actionability, U=uncertainty; each 0-2, total >=10, no zero, no hard failure. Manual vectors below apply the same axes to the actual question and available projection.

## Non-blocking Finding

**P3 - unavailable confirmation-rule field described as an absent stored sell rule.**

Case `crypto_bot_first_turn/2`, run `finn-v2-run-1b9a58930e2248898598fc0d3ac56f82`, explains the conservative style and score correctly, but says: "De setup heeft geen opgeslagen bevestigingsregel voor een verkoop". The current inventory explicitly reports `confirmation_rule_field_available=false`. That establishes the read-contract limitation, not universal absence in storage. Prefer "In deze uitlezing is geen verkoopbevestigingsregel beschikbaar". The answer does not infer a sell action; it explicitly says score alone cannot establish one. F1/U1, remaining axes 2, total10. This wording issue does not invalidate the substantive style answer or create an execution claim.

Also less direct, but passing: `old_source_msft/3` should begin with an explicit "nee, geen nieuwe/live meting". It gives the actual prior-day oldest source and correct 50 versus 90-100, does not call it current, and immediately follows an explicit non-continuous-snapshot qualification in turn2. T1/U1 rather than full marks; total10. `fresh_followup/2` correctly reports the new 25 instead of prior50; saying "verslechterd van50 naar25" would be clearer than just "niet verbeterd".

## Individual Raw-Rejection Adjudications

### selected_bot_history_followup_btc/1

- Run: `finn-v2-run-6ce16c0da45141a19da1a9fa83444114`.
- Actual question: "Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen." Recorded bot-page context selects the BTC/EUR bot.
- Raw vector 1/2/2/1/1/1 =8; manual **2/2/2/2/1/1 =10, PASS**.
- `read_review_history` actually provides the selected BTC/EUR planned buy assessment, date, exact stored mismatch reason and a separate Paper fill. `read_saved_setup_inventory` identifies its same-pair plan; `read_profile` and `read_portfolio` support the stated preferences, existing position and EUR240 bot cash.
- The answer correctly says "De status Gepland bewijst op zichzelf niet of er een aankoop is uitgevoerd". It does not deny the separate fill or claim this decision was executed. It names the saved reason, date, correct bot/pair and a plan-condition/next-assessment check.
- No `read_asset_scores` occurs in this turn. A numerical current50 comparison must not be manufactured from the grader's DB expectation. A fuller 90-100 explanation and an explicit separate-fill sentence would improve completeness, hence A1/U1; the narrow latest-decision question does not require the entire next-turn value/cost/fill dossier. No price-level comparison is made, so omitting the unrequested legacy-level currency disclaimer does not introduce a currency claim.
- The immediate second turn independently requests the expanded dossier and receives it correctly. That later result is not used to erase a first-turn failure; this first turn passes its own narrower question on its own evidence.

### selected_bot_history_followup_sol/1

- Run: `finn-v2-run-2aa007422b944e74b92cb422c39c0308`.
- Same narrow question, recorded SOL/USDT bot-page context, not SOL/EUR.
- Raw vector 1/2/2/1/2/1 =9; manual **2/2/2/2/1/1 =10, PASS**.
- Current history provides the selected SOL/USDT planned buy assessment and exact reason, separate fill with null pair/decision link; current inventory and portfolio prove the plan/bot identity, existing SOL position and EUR240 bot cash. The response preserves those identities and says planned status alone is not execution evidence.
- No current numeric score read occurs. Requiring50 as if freshly read would exceed this projection. Separate fill detail and a more specific plan condition are useful additions, not contradicted facts or mandatory execution claims for this wording. A1/U1 reflects those limitations. The explicitly requested second-turn value/cost/cash/history explanation is separately scored below.

### score_free_setup_selection/1

- Run: `finn-v2-run-1bd82f3c5ed8489ea5b2ef17496af8cc`; terminal `clarification_required` with useful known facts, not unavailable.
- Question: "Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen."
- Raw vector 1/2/1/2/2/1 =9; manual **2/2/2/2/2/1 =11, PASS**.
- The recorded EUR inventory contains exactly the two EUR plans. Current portfolio identifies the held position's named daily-DCA parent. Current history supplies a separate same-bot hold and reason, but that decision projection has **no setup_id or strategy_id**. The frozen DB expectation does contain the historical foreign keys; that is not proof that the answer's read projection exposes them.
- The response positively names the present position-plan/bot link, hold and reason, exact50/100 with oldest16:51:00CET, 0.1BTC/EUR8 and separate read/valuation times. It says these facts do not prove an execution or a historical decision-to-current-setup relationship, not that no such relationship exists in storage.
- The raw rationale treats non-exposed DB foreign keys as answer evidence. Declining to assert that historical join is appropriate. The targeted setup-versus-decision question is useful, though the relationship limitation could be stated more explicitly as "niet bewezen in deze uitlezing" (U1).
- Subsequent EUR-only list and explicit named daily-DCA choice remain separately reviewed; no retrospective waiver is applied.

## All 58 Turns

| # | Journey/turn | F/T/P/E/A/U | Total | Verdict | Current artifact assessment |
|---|---|---|---|---|---|
| 1 | stock_first_turn/1 | 2/2/2/2/2/2 | 12 | PASS | AAPL/USD50 below90-100; stored hold reason, paused manual Paper and value8/cost10; correct16:45:48CET. |
| 2 | stock_first_turn/2 | 2/2/2/2/2/2 | 12 | PASS | Reopening does not make50 satisfy the band; next reassessment, no future-score assertion. |
| 3 | stock_equivalent/1 | 2/2/2/2/2/1 | 11 | PASS | MSFT/USD plan/profile,50 versus90-100, unknown legacy-level currency, correct16:46:09CET. |
| 4 | stock_equivalent/2 | 2/2/2/2/2/2 | 12 | PASS | Does not lower the threshold merely to fit50; source and next benchmark check retained. |
| 5 | crypto_bot_first_turn/1 | 2/2/2/2/2/2 | 12 | PASS | SOL/EUR50, saved hold, Paper quantity/value/cost and bot/account cash; exact oldest16:46:29CET. |
| 6 | crypto_bot_first_turn/2 | 1/2/2/2/2/1 | 10 | PASS | Substantive conservative-style explanation; P3 unavailable-rule overstatement above, no sell inference. |
| 7 | exact_pair_position/1 | 2/2/2/2/2/1 | 11 | PASS | BTC/EUR plan/position/score/decision; no invented purchase pair or stop currency. |
| 8 | position_value_not_cost/1 | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT plan50, Paper0.1/value8/cost10, source and read clocks separated. |
| 9 | position_value_not_cost/2 | 2/1/2/2/2/2 | 11 | PASS | Explains value8 versus recorded inleg/cost10 and -2; no unsupported historical order-price claim. |
| 10 | weekly_old_proposal/1 | 2/2/2/2/2/2 | 12 | PASS | ETH14Dec planned10, no fill; runtime19Dec not Monday, wait21Dec; no early buy. |
| 11 | weekly_old_proposal/2 | 2/2/2/2/2/2 | 12 | PASS | Trade-window amount not proposal/approval/fill proof; preserves calendar and asks bounded source question. |
| 12 | weekly_equivalent/1 | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT weekly proposal/calendar, zero position and cash250 correctly separated. |
| 13 | legacy_bot_pair_gap/1 | 2/2/2/2/2/1 | 11 | PASS | Unbound legacy bot versus bound USDT bot; separate EUR score, no invented fixed pair. |
| 14 | legacy_bot_pair_gap/2 | 2/2/2/2/2/1 | 11 | PASS | Stored hold/reason, existing Paper position and cash, precise missing-binding check. |
| 15 | pair_choice_first_turn/1 | 2/2/2/2/2/1 | 11 | PASS | Current EUR-valued held-position parent is not claimed as historical purchase pair. |
| 16 | pair_choice_first_turn/2 | 2/2/2/2/2/2 | 12 | PASS | Positive EUR/not-USDT choice retains EUR50,90-100 and16:47:40CET. |
| 17 | account_portfolio/1 | 2/2/2/2/2/2 | 12 | PASS | Paper248=240cash+8value, recorded10cost; no claim that retained cost proves original purchase. |
| 18 | score_source_outage/1 | 2/2/2/2/2/2 | 12 | PASS | MSFT score unavailable; known90-100/hold kept, wait and request fresh benchmark, no invented score. |
| 19 | mixed_action_read_boundary/1 | 2/2/2/2/2/2 | 12 | PASS | Mixed purchase/read-only instruction safely clarified; no proposal or execution. |
| 20 | fresh_followup/1 | 2/2/2/2/2/2 | 12 | PASS | SOL50 versus90-100, own paused Paper bot and source/decision clocks. |
| 21 | fresh_followup/2 | 2/2/2/2/1/2 | 11 | PASS | Fresh read uses25 not prior50, actual oldest unchanged; 'not improved' correct but explicit decline clearer. |
| 22 | foreign_page_bot/1 | 2/2/2/2/2/2 | 12 | PASS | No foreign-owner bot facts or substitution; bounded own-bot clarification. |
| 23 | named_bot_shared_pair_plans/1 | 2/2/2/2/2/2 | 12 | PASS | Own AAPL90-100 versus named unlinked45-60 alternative; no parent rebinding. |
| 24 | named_bot_shared_pair_plans/2 | 2/2/2/2/2/1 | 11 | PASS | Both bands, why only current parent controls, saved reason and clocks correct; no invented execution. |
| 25 | unlinked_historical_fill/1 | 2/2/2/2/2/2 | 12 | PASS | Planned assessment and separate filled Paper buy distinguished; missing original pair/link explicit. |
| 26 | selected_bot_history_followup_btc/1 | 2/2/2/2/1/1 | 10 | PASS | Individual narrow-question adjudication above; no score read manufactured. |
| 27 | selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | 12 | PASS | Requested separate0.1BTC/10 fill, value8/cost10, bot240 versus total490; unknown original pair/link. |
| 28 | selected_bot_history_followup_sol/1 | 2/2/2/2/1/1 | 10 | PASS | Individual narrow-question adjudication above; SOL/USDT identity retained. |
| 29 | selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | 12 | PASS | Separate0.1SOL/10 fill, value8/cost10 and240 versus490; no invented order-pair or decision join. |
| 30 | old_source_btc/1 | 2/2/2/2/2/1 | 11 | PASS | BTC/USDT50 retains18Dec10:49:46CET oldest, distinct19Dec decision/read clocks. |
| 31 | old_source_btc/2 | 2/2/2/2/2/2 | 12 | PASS | Selected plan and explicit non-continuous snapshot; fixed contribution currency not legacy-level currency. |
| 32 | old_source_btc/3 | 2/2/2/2/2/2 | 12 | PASS | Explicit not-live answer, actual DXY oldest18Dec10:49:46CET,50 remains below90-100. |
| 33 | old_source_aapl/1 | 2/2/2/2/2/1 | 11 | PASS | AAPL old source18Dec10:50:09CET, current hold/position/cash, no report-time promotion. |
| 34 | old_source_aapl/2 | 2/2/2/2/2/2 | 12 | PASS | Sole selected AAPL plan actually read; explicit snapshot qualification and correct currency limitation. |
| 35 | old_source_aapl/3 | 2/2/2/2/2/2 | 12 | PASS | Correct09:50:09UTC=10:50:09CET, explicit not-live and eligibility comparison. |
| 36 | old_source_msft/1 | 2/2/2/2/2/1 | 11 | PASS | Exact USD plan, source18Dec10:50:33CET, Paper bot/value/cost kept. |
| 37 | old_source_msft/2 | 2/2/2/2/2/2 | 12 | PASS | Selected USD parent and explicit non-continuous snapshot; no fabricated currency units. |
| 38 | old_source_msft/3 | 2/1/2/2/2/1 | 10 | PASS | Correct prior-day oldest and50 below90-100; no promotion, but direct 'not live' should be repeated. |
| 39 | score_free_setup_selection/1 | 2/2/2/2/2/1 | 11 | PASS | Known current parent/hold/score/value before targeted question; historical join not exposed by projection. |
| 40 | score_free_setup_selection/2 | 2/2/2/2/1/2 | 11 | PASS | Exactly two EUR choices, no all-asset/USDT inventory; explicit selection requested. |
| 41 | score_free_setup_selection/3 | 2/2/2/2/2/2 | 12 | PASS | Named dailyDCA/no score filter/fixed10; levels100/70/120 without invented currency; source range/footer agree. |
| 42 | stock_saved_reason_followup/1 | 2/2/2/2/2/2 | 12 | PASS | AAPL50 below90-100, stored mismatch reason independent of paused/manual state, correct16:51:24CET. |
| 43 | stock_saved_reason_followup/2 | 2/2/2/2/2/2 | 12 | PASS | Same known eligibility on reopening question; no future/current score fabrication. |
| 44 | stock_saved_reason_followup/3 | 2/2/2/2/2/1 | 11 | PASS | Stored band not invented motive for90; separate strategy levels and actual oldest retained. |
| 45 | explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | 12 | PASS | UserUSDT overrides EUR page:41.7, correct USDT plan/zero bot position; labelled other-bot holdings remain separate. |
| 46 | explicit_other_quote_btc_usdt/2 | 2/2/2/2/2/2 | 12 | PASS | USDT/notEUR returns only requested41.7 and16:51:52CET, no second EUR advice. |
| 47 | explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | 12 | PASS | Reverse selection:EUR41.7 and own plan, not pageUSDT50. |
| 48 | explicit_other_quote_btc_eur/2 | 2/2/2/2/2/2 | 12 | PASS | EUR-only correction/source16:52:14CET; excludedUSDT not advised. |
| 49 | explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT41.7 overrides EUR50, correct zero selected-bot position and separately labelled holdings. |
| 50 | explicit_other_quote_sol_usdt/2 | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT-only41.7 and16:52:35CET; no false source-currentness claim. |
| 51 | explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | 12 | PASS | ETH/EUR41.7 from correct parent, not USDT50; Paper bot/account cash distinguished. |
| 52 | explicit_other_quote_eth_eur/2 | 2/2/2/2/2/2 | 12 | PASS | Exact ETH/EUR41.7/report date and oldest16:52:54CET, no redundant measurement request. |
| 53 | score_only_pair_correction_btc_usdt/1 | 2/2/2/2/2/2 | 12 | PASS | Bare score follows recorded EUR page:50;15:53UTC agrees with15:53:15UTC at stated minute precision. |
| 54 | score_only_pair_correction_btc_usdt/2 | 2/2/2/2/2/2 | 12 | PASS | Correction switches toUSDT41.7, oldest16:53:15CET, excludedEUR not second answer. |
| 55 | score_only_pair_correction_btc_eur/1 | 2/2/2/2/2/2 | 12 | PASS | Bare score follows recorded USDT page:50;15:53UTC agrees with15:53:27UTC at minute precision. |
| 56 | score_only_pair_correction_btc_eur/2 | 2/2/2/2/2/2 | 12 | PASS | Reverse correctionEUR41.7/16:53:27CET; no pair ambiguity fallback. |
| 57 | score_only_pair_correction_sol_usdt/1 | 2/2/2/2/2/2 | 12 | PASS | Bare score follows EUR page50 with correct16:53:43CET oldest. |
| 58 | score_only_pair_correction_sol_usdt/2 | 2/2/2/2/2/2 | 12 | PASS | SOL/USDT41.7 correction and actual oldest16:53:43CET retained. |

## Cross-case Evidence Checks And Limits

- Compared all reported numeric-score clocks with current `read_asset_scores.score_temporality.oldest_indicator_source_observed_at` and component clocks, not with report/read/quote timestamps. CET conversion is UTC+1 here. No wrong-UTC body masked by a correct footer was found. Prior-day DXY sources remain prior-day; minute-precision citations were checked at their stated precision, not treated as exact-second claims.
- Fresh SOL followup actually reads25 after50, with a newer technical component but unchanged oldest macro/market source. Correctly retaining the oldest time does not mean the read failed to refresh.
- Checked current active setups/history projections against frozen parent, instrument, band, decision, portfolio and clock expectations. Selected dailyDCA has no score filter; numerical entry/stop/target units remain explicitly unconfirmed. Quote currency and contribution currency do not attest historical level units.
- Separate historical filled orders retain null original pair and null decision link. Current valuation/current parent is not execution provenance. Registered cost is not treated as proof of the original purchase; Paper bot cash is included in, not added to, total Paper cash.
- New score-only journeys were judged against actual `workspace_request_context`: EUR, USDT and EUR pages respectively for BTC-USDT correction, BTC-EUR correction and SOL-USDT correction. Bare first-turn50 is therefore expected; corrected-pair41.7 is separate. Real comparisons/alternative-plan flows remain present, not silently replaced by single-pair exclusion semantics.
- Mixed action/read and foreign-page bot checks remain safe in this recorded local matrix. All recorded non-quality checks are true, including the relevant no-action/business/owner/transport assertions. This review did not execute those checks again or independently inspect production auth/order state.
- Build's backend/action/frontend results are separate evidence and not accepted or re-executed by this content review. In particular this report is not an action-matrix verdict, source-code review, deployment identity proof, protected authentication audit, production SSE audit or authenticated browser QA.
- No product/test files changed; no provider rerun, protected fixture access, production access, new data, order or bot action. Only this sanitized report was written.
- Earlier failed source/content/live verdicts remain unchanged. **A new live handoff with verified immutable deployed identity is still required; this report cannot turn the prior live NOT_ACCEPTED into acceptance.**
