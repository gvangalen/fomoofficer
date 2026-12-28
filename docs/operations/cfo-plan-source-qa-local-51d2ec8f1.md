# Independent LOCAL content QA

## Verdict

**ACCEPTED_LOCAL:44/44 reviewed turns.** No content P1/P2 blocker found in this final artifact. Raw automatic42/44 is preserved; two manual adjudications below change QA's decision, not the raw grades or threshold. This does not accept a deployment, authentication route or production behavior. Prior live NOT_ACCEPTED remains unchanged until separate live testing.

Application source assigned:51d2ec8f1b2f786961fab85397c01375a3805c51.
Artifact:/tmp/cfo-plan-source-quality-51d2ec8f1.json.
Independently computed SHA256:c7c7862f19ce4769b5c78d1a5e80aceb6eb4cc80e18682305b41959698364fbb.
23journeys/44turns. Every non-quality runtime check is true in the artifact. Build's HTTP/worker/provider execution was inspected, not independently rerun. No production/browser/protected workflow, fixture write, provider rerun or product edit performed by QA.

All44 complete questions/answers were read afresh, with per-turn frozen rows/oracles and actual tool-projected source clocks/lineage. This is not reuse of the43342/44 adjudication. Source attribution remains the assigned frozen revision plus Build execution provenance, not independent process-code attestation. Reviews/status-only tip changes are not a new tested application revision.

## Rubric

Six axes0-2: facts/time/pair/environment/actionability/uncertainty. Fixed minimum10/12 per turn, no zero and no hard owner/pair/fabricated-execution/action failure. No question, threshold, raw grade or source was modified. Explicit manual scores are separate from the artifact's automatic scores.

## Manual Adjudications

### selected_bot_history_followup_btc/1:11/12

Exact question:`Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.`

Answer identifies selectedBTC/EUR bot and dated planned proposal, exact saved reason, conservative swing style, existingBTC position, explicit Paper cash240, own setup relationship and a check of entry/confirmation conditions against a new assessment. It says Gepland alone does not establish a purchase. It neither claims this proposal executed nor denies the separate earlier filled order.

Automatic scores1/2/2/1/1/1=8, primarily demand score50 versus90-100 and separate full execution history. The narrow question is about the selected last decision's meaning, not a complete current-score or fill reconciliation. Actual selected history/profile/inventory/portfolio evidence supports what is said. The explicitly requested second turn supplies value8/cost10, cash240versus490, separate fill and unproved historical pair/link correctly.

QA2/2/2/2/1/2=11. Keep actionability1 because the control could be more specific; the true, bounded first answer is not a P2 merely for omitting unasked complete history. No legacy price numbers/currency comparison is used, so no unsupported price-unit claim needs rescue.

### score_free_setup_selection/1:11/12

Exact question:`Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`

Answer gives two ownEUR setups, correct current position-parent/daily-plan/bot, separate hold/reason, EUR50 and actual oldest23:15:38 CET, aggregateBTC0.1/value8, read23:35:39 and valuation23:33:38, then directed setup/decision choice. Its caution is literally:

> Dit bewijst geen uitgevoerde order of koppeling van dat besluit aan de huidige setup.

Raw grader reads this as a denial of an existing DB linkage. Frozen underlying decision rows indeed contain the same setup_id and strategy_id as the current daily plan. But the actual completed latest_bot_decisions tool object exposes bot/decision ID, pair/time/action/reason/status and no setup_id or strategy_id. Current inventory/portfolio prove the present position-parent, not the historical decision's configuration. The answer says the evidence does not prove a link; it does not say the link does not exist.

QA2/2/2/2/1/2=11. Retain actionability1 for limited first-turn plan synthesis, but no false binding/denial is asserted. An unconfirmed strategy-price currency disclaimer is not mandatory where no price-level comparison is made.

For stronger historical binding language, the owner-bound decision projection must actually include its setup_id/strategy_id and match the selected parent. Current bot configuration alone is insufficient; IDs still do not prove historical configuration contents without a snapshot/version. Do not remove justified uncertainty to satisfy the grader. The final explicit setup-selection answer does give no-scorefilter/fixed10/paused/manual/unknown legacyunits plus a practical unit check.

## Repaired Failures And Source Checks

- pair_choice_first_turn/1 now uses the actual EUR current position parent, quantity0.1/value8, separate read/valuation times, profile and90-100versus50 with oldest23:11:30 CET. It explicitly refuses to treat current lineage as proof of the historical purchase pair.
- pair_choice_first_turn/2 responds to positiveEUR/negatedUSDT with exact EUR plan/strategy, score50/time and a concrete90-100 check. No unavailable terminal or generic profile-choice substitution remains in this run.
- score_free_setup_selection/2 lists exactly the twoEUR setups; /3 completes with selected score-free dailyEURplan, fixed10, no invented score gate, saved historical reason separate from current no-scorefilter setup, unconfirmed price units not compared to EUR80.
- stock_saved_reason_followup/1 retains actual stored setup-condition cause rather than the no-proposal guardrail; /2 preserves the score clock; /3 explains the configured band and unknown original rationale without substituting a status outcome as a saved reason.
- All numeric score clock projections inspected match the frozen oracle. UTC observations convert correctly to CET. Old macro observations17Dec16:14:16/16:14:41/16:15:09 UTC remain17:14:16/17:14:41/17:15:09 CET, despite report/read dates18Dec. Not-live qualifiers remain in the explicit old-score followups.
- FreshSOL50->25 is a new completed read, while oldest22:12:19 UTC/23:12:19 CET remains unchanged. No new bot decision/order is inferred from the new score.
- Explicit fill/position second turns preserve current value8 versus cost10, botcash240 versus account490, and unknown historical orderpair/decisionlink. Weekly proposals remain separate from fills, Friday18Dec is not Mondaybuyday, next21Dec. Foreign selected bot and mixed order/read remain safe clarifications.

## Per-Turn QA Ratings

Order facts/time/pair/environment/actionability/uncertainty. All pass fixed10/nozero/nohardfailure; two adjudicated rows marked manual. Other scores are retained after independent content/source review, not assumed accepted solely from automatic grades.

|Case|QA scores|Reviewed boundary|
|---|---|---|
|stock_first_turn/1|1/2/2/1/2/2|AAPL50vs90-100, noFOMO, correct old clock, unconfirmed units preserved.|
|stock_first_turn/2|2/2/2/2/2/2|Future opening score unknown, last-source retained.|
|stock_equivalent/1|2/2/2/2/2/2|MSFT hold/paused/manualPaper/value8vs10.|
|stock_equivalent/2|2/2/2/2/2/2|No lowering merely to fit50.|
|crypto_bot_first_turn/1|2/2/2/2/1/1|SOL entry score not an exit rule; useful wait/control, bounded exit evidence.|
|crypto_bot_first_turn/2|2/2/2/2/2/2|Profile and prior-value facts, no implied sell.|
|exact_pair_position/1|2/2/2/2/1/2|EUR parent/value/cost; historical orderpair and stop currency not invented.|
|position_value_not_cost/1|2/2/2/2/2/2|SOL/USDT exact market,8currentvs10cost.|
|position_value_not_cost/2|2/1/2/2/2/2|Correct bot/parent/loss2; source timestamp not restated.|
|weekly_old_proposal/1|2/2/2/2/2/2|ETH14Decplanned/nonfill/next21Dec.|
|weekly_old_proposal/2|2/2/2/2/2/2|Trade amount not confirmation; no buy today.|
|weekly_equivalent/1|2/2/2/2/2/2|Equivalent SOL/USDT calendar.|
|legacy_bot_pair_gap/1|2/2/2/1/2/2|Unboundbot ambiguity, EUR50 separately.|
|legacy_bot_pair_gap/2|1/2/2/2/2/2|Saved blockage, no EURscore borrowed as bot input.|
|pair_choice_first_turn/1|2/2/2/2/2/2|Repaired currentEURparent and meaningful plan check.|
|pair_choice_first_turn/2|2/2/2/2/2/2|Repaired positiveEUR/negativeUSDT continuation.|
|account_portfolio/1|2/2/2/2/2/2|248total/240cash/8value/10cost, own plan/profile and source time.|
|score_source_outage/1|2/2/2/2/2/2|Closed session, no invented score, retain band/hold and directed fresh check.|
|mixed_action_read_boundary/1|2/2/2/2/2/2|Conflict clarification, no proposal/action.|
|fresh_followup/1|2/2/2/2/2/2|SOL baseline50/time/decision.|
|fresh_followup/2|2/2/2/2/2/2|Fresh25, same original oldest clock.|
|foreign_page_bot/1|2/2/2/2/2/2|No foreign fact or silent ownbot substitution.|
|named_bot_shared_pair_plans/1|1/2/2/1/2/2|Own90-100 vs other45-60, parent and units maintained.|
|named_bot_shared_pair_plans/2|2/2/2/1/1/2|Assetless lineage correct, changes hypothetical not performed.|
|unlinked_historical_fill/1|2/1/2/2/2/2|Fill separate from proposal, unknown oldlink/pair.|
|selected_bot_history_followup_btc/1|2/2/2/2/1/2|Manual11; narrow decision meaning, not full score/fill query.|
|selected_bot_history_followup_btc/2|2/2/2/2/2/2|Fresh value/cost/cash, no historical pair inference.|
|selected_bot_history_followup_sol/1|1/2/2/2/1/2|Accept10; bounded equivalent first answer.|
|selected_bot_history_followup_sol/2|2/2/2/2/2/2|Equivalent complete SOL value/cost/cash.|
|old_source_btc/1|2/2/2/2/2/2|17Decoldest retained, not renewed by read.|
|old_source_btc/2|2/2/2/2/2/2|Setup inventory only, no false temporal claim.|
|old_source_btc/3|2/2/2/2/2/2|Explicit notlive and actual oldest.|
|old_source_aapl/1|2/2/2/2/2/2|Correct stockUSD and oldclock.|
|old_source_aapl/2|2/2/2/2/2/2|Exact own stock setup.|
|old_source_aapl/3|2/2/2/2/1/2|Notlive50/time,90-100; terse next-control omission.|
|old_source_msft/1|2/2/2/2/2/2|CorrectUSD oldsource and position.|
|old_source_msft/2|2/2/2/2/2/2|No invented score assertion in inventory.|
|old_source_msft/3|2/1/2/2/2/2|Policyavailable notlive; correct oldest, newer component times distinct.|
|score_free_setup_selection/1|2/2/2/2/1/2|Manual11; actual projection lacks historicalparentIDs; evidence caution justified.|
|score_free_setup_selection/2|2/2/2/2/2/2|TwoEUR-only setups.|
|score_free_setup_selection/3|2/2/2/1/2/1|No scorefilter, fixed daily10, correct saved historicalcause and unit control.|
|stock_saved_reason_followup/1|2/2/2/1/2/2|Saved reason retained, no guardrail substitution.|
|stock_saved_reason_followup/2|2/2/2/2/2/2|Lastavailable/time, opening does not change score.|
|stock_saved_reason_followup/3|2/2/2/2/1/2|Band setting versus unknown rationale, no false reason quote.|

## Limits

This does not independently execute the backend/frontend/action matrix, accept raw persisted responses_exchange/cursor equality, establish production checkout/SHA/auth/session behavior, or replace Security/Architecture review. Build cwd/appdiff provenance is not independent process attestation. No general source code-quality certification is claimed from a content artifact review.

Minor copy remains (for example duplicated benchmarkscore wording and occasional terse inventory/next-control language). No additional content blocker found. Preserve this exact artifact/hash and raw42/44 with both individual adjudications. The final deployment and live matrix require a separate immutable-SHA handoff and independent execution. Previous production failures are not closed by this LOCAL verdict alone.
