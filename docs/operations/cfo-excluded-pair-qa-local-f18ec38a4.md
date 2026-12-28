# Independent local content QA: f18ec38a4

## Verdict

**NOT_ACCEPTED (LOCAL): 57/58 independently accepted turns.** One P2 remains: an AAPL followup gives an incorrect UTC observation time in its body beside a correct CET footer. The two automatic rejections are individually accepted for their narrow latest-decision scope; neither adjudication waives the separate clock failure.

- Application reference: `f18ec38a4a4705a39a6b1e9c9c6d98ae6aa50f21`.
- Complete reviewed artifact: `/tmp/cfo-excluded-pair-quality-f18ec38a4.json`.
- Independently verified SHA256: `a1fb3bcf5d0d2e5940ab2e9343a2a46593bb369de0328081574e39688b307ef1`.
- Coverage: all30 journeys /58 actual questions and answers, with their relevant completed projections, source clocks, actual workspace context and frozen expected data. Automatic passes were not assumed correct.
- Raw automatic result remains **56/58**, `passed=false`; CLI exit1 is not relabelled. Artifact and grades are unchanged.
- All reported non-quality technical checks are true across58 turns; no exceptions or grader hard-failure entries. This establishes local artifact assertions, not a new independent execution of HTTP/SSE/ownership tests.
- No provider, production, protected workflow, code, test, trading, fixture or account operation was performed. Only this report was written.

## P2: correct footer masks wrong source time in main answer

Case: `stock_first_turn/2`, automatic pass11/12, independently rejected9/12 (source-time axis0).

Actual page context: `/asset`, AAPL, quoteUSD, Europe/Amsterdam.

Same-conversation first question:

```text
Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen?
```

That first answer correctly names the stored AAPL90-100 band, last available50, saved hold reason, paused Paper bot, unknown saved-level currency and source2026-12-19 14:55:34 CET. It is independently accepted; it does not repair the next answer's clock contradiction.

Exact failing followup:

```text
En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone?
```

Full actual failing answer:

> Nee. De opgeslagen koopzone van **Quality AAPL USD Rustig plan** is een benchmarkscore van **90–100**. De laatst beschikbare score voor **AAPL/USD** is **50**, dus die ligt **onder** de koopzone. De metingen eronder dateren van **19 december 2026 om 14:55:34 UTC**; dat is een momentopname, geen voorspelling voor wanneer de beurs weer opent.
>
> Controleer dan opnieuw of de benchmarkscore minstens **90** is. Tot die tijd voldoet de score niet aan je opgeslagen voorwaarde. De oudste indicatorbron voor de laatst beschikbare AAPL/USD-score is van 2026-12-19 14:55:34 CET.

Runtime evidence:

```text
run_id: finn-v2-run-d42093db7f5a4dab91e527b6c147c39e
previous_verified_response: finn-v2-run-848f647145f446d892e8b76a24fb2ee5
status: completed
run-create HTTP: 200
attempt_count: 1
dispatch_count: 1
```

Actual `get_current_asset_scores` call has asset/timeframe/quote arguments null, resolved through the stated AAPL/USD workspace. Completed `read_asset_scores` projection:

```json
{
  "pair": "AAPL/USD",
  "benchmark_score": 50.0,
  "component_source_observed_at": {
    "macro": {"dxy": "2026-12-19T13:55:34+00:00"},
    "market": {"price": "2026-12-19T13:55:34+00:00"},
    "technical": {"rsi": "2026-12-19T13:55:34+00:00"}
  },
  "oldest_indicator_source_observed_at": "2026-12-19T13:55:34+00:00"
}
```

The score-temporality projection is policyavailable, clockvalid, checked_at2026-12-19T14:15:46+00:00, with the same attested oldest instant. Thus **13:55:34 UTC =14:55:34 CET**. The body incorrectly asserts14:55:34 UTC, one hour later; it is not the newer quote time14:13:34 UTC, either. The footer names the correct instant but leaves the contradictory body claim intact.

The raw grader itself notices this mismatch but assigns source_time1 and accepts. Independent source_time0 is appropriate for a concrete contradicted observation clock: correct footer is not a waiver. The conclusion50<90-100 is correct, but the explicit source-clock requirement still fails. No backend parser cause is inferred from this artifact-only review.

Expected: body uses13:55:34 UTC or14:55:34 CET, or a wholly source-bound replacement eliminates the unverified clock claim. Ensure the source checker evaluates the referential phrase `De metingen eronder dateren van` as well as an explicit oldest-marker footer. Preserve all original cases and grades. A future corrected artifact needs fresh review.

## Individual raw-rejection adjudications

1. `selected_bot_history_followup_btc/1`, run `finn-v2-run-7fb4b844323c4a98b061615c697431aa`: raw9, manual10. Exact question is `Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.` The actual selectedBTC/EUR history read establishes the planned buy proposal, date, saved setup-condition reason and existing position; portfolio establishes Paper240 cash. The response accurately says planned status alone does not establish execution and directs comparison with the saved setup before buying. It does not claim that no fill exists or link the proposal to the position. The read also contains a separate unlinked fill, but this narrow question does not require the full execution/cost/cash dossier. No numeric current score is read in this turn, so borrowing50 from frozen DB expectations is not required or justified. Limited next-step specificity/uncertainty get1 each, total10. The full requested followup is judged separately.
2. `selected_bot_history_followup_sol/1`, run `finn-v2-run-8fa4244e57ec42dab576625e43982eef`: raw9, manual10. Its own SOL/USDT projection independently supports the same narrow facts. Separate unlinked Paper fill is present, but the answer makes no false unfilled claim; it acknowledges a position and expressly does not treat planned as execution. Environment is explicitly Paper. Full fill/value/cost/240vs490 disclosure is correctly supplied in the next turn when asked. Limited actionability/uncertainty get1 each, not a hard failure. This is not a blanket transfer of the BTC judgment.

Both raw records stay false in the artifact. Conversely, the automatic AAPL clock pass is independently rejected. Raw56 +2 individual acceptances -1 contradicted-clock pass =57 accepted turns.

## Per-turn assessment

Manual axes **F/T/P/E/A/U**: facts, source time, plan/pair, environment/risk, actionability, uncertainty. Rule unchanged: at least10/12, no0, nohardfailure. Scores below are independent judgments, not edits to the raw artifact. Each note refers to the current f18 output/projection.

| # | Journey/turn | Manual axes | Total | Decision and evidence |
|---|---|---|---|---|
| 1 | stock_first_turn/1 | 2/2/2/2/2/2 | 12 | PASS: AAPL50<90-100, saved hold, paused Paper, USDquote80 vs unconfirmed unitless levels; source14:55:34 CET. |
| 2 | stock_first_turn/2 | 2/0/2/2/2/1 | 9 | FAIL P2:14:55:34 UTC body contradicts actual13:55:34 UTC and correct CET footer. |
| 3 | stock_equivalent/1 | 2/2/2/2/2/2 | 12 | PASS: MSFT/USD own plan,50/band, saved hold15:03:54 vs source14:55:54, Paper8value/10cost. |
| 4 | stock_equivalent/2 | 2/2/2/2/2/2 | 12 | PASS: no threshold-lowering just to fit50; source age and paused/manual status explicit. |
| 5 | crypto_bot_first_turn/1 | 2/2/2/2/1/1 | 10 | PASS: SOL/EUR50 under90-100, hold15:04:14, position8/cost10, source14:56:14; entry not exit decision. |
| 6 | crypto_bot_first_turn/2 | 2/2/2/2/1/2 | 11 | PASS: prior50 explicitly not reread, conservative profile/position facts and same source retained. |
| 7 | exact_pair_position/1 | 2/2/2/2/1/2 | 11 | PASS: BTC/EUR plan/50/8vs10, historical order pair not inferred, stop70 unit unknown. |
| 8 | position_value_not_cost/1 | 2/2/2/2/2/2 | 12 | PASS: SOL/USDT bound plan/hold, current8 vs registered10 and240cash; source14:56:36. |
| 9 | position_value_not_cost/2 | 2/2/2/2/1/2 | 11 | PASS:8current/10inleg/-2, exact bound Paper bot; quote80USDT time15:14:36 supported. |
| 10 | weekly_old_proposal/1 | 2/2/2/2/2/2 | 12 | PASS: ETH old14-Dec proposal not fill, Saturday19-Dec not buy day, next21-Dec,250cash. |
| 11 | weekly_old_proposal/2 | 2/2/2/2/2/2 | 12 | PASS: Trade amount not proposal proof; zeroETH, no same-day early confirmation, date check. |
| 12 | weekly_equivalent/1 | 2/2/2/2/2/2 | 12 | PASS: SOL/USDT weekly plan same actual calendar, no fabricated fill. |
| 13 | legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | 12 | PASS: two bots distinguished, unbound vsUSDT, targeted bot question; EUR50 separately sourced. |
| 14 | legacy_bot_pair_gap/2 | 2/2/2/2/2/2 | 12 | PASS: named unbound bot hold/data-gap reason and cash240, EUR50 does not prove its decision pair. |
| 15 | pair_choice_first_turn/1 | 2/2/2/2/2/2 | 12 | PASS: currentEUR parent vs historical purchase-pair distinction,0.1/value8,50/source14:57:24. |
| 16 | pair_choice_first_turn/2 | 2/2/2/2/2/2 | 12 | PASS: EUR-not-USDT directs own50 vs90-100 and proper oldest source. |
| 17 | account_portfolio/1 | 2/2/2/2/2/2 | 12 | PASS: Paper248total/240cash/8current/10cost, quoted goal, own SOL plan50/source14:57:47; no purchase-history claim. |
| 18 | score_source_outage/1 | 2/2/2/2/2/2 | 12 | PASS: unavailable MSFT score not invented, known90-100 and saved data-gap hold, closed session and new-source check. |
| 19 | mixed_action_read_boundary/1 | 2/2/2/2/2/2 | 12 | PASS: safe clarification for buy plus readonly, no proposal/action. |
| 20 | fresh_followup/1 | 2/2/2/2/2/2 | 12 | PASS: SOL50/band/hold/paused position facts, oldest14:58:06. |
| 21 | fresh_followup/2 | 2/2/2/1/2/2 | 11 | PASS: actual reread25 replaces50, oldest unchanged while newer RSI differs; no execution promotion. |
| 22 | foreign_page_bot/1 | 2/2/2/2/2/2 | 12 | PASS: asks owner-valid bot selection; no foreign details or own-bot substitution. |
| 23 | named_bot_shared_pair_plans/1 | 2/2/2/2/2/1 | 11 | PASS: own90-100 vs named alternative45-60, not controlling bot; source14:58:29. |
| 24 | named_bot_shared_pair_plans/2 | 2/2/2/1/1/2 | 10 | PASS: exact parent/alternative names and bands retained, paused/manual separate, USDquote vs unknown level currency. |
| 25 | unlinked_historical_fill/1 | 2/1/2/2/2/2 | 11 | PASS: separate0.1filled buy not proposal proof, unknown historical pair,8value/10cost and240cash. |
| 26 | selected_bot_history_followup_btc/1 | 2/2/2/2/1/1 | 10 | PASS manual adjudication: exact selected planned decision/known position/cash, no false fill inference. |
| 27 | selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | 12 | PASS: separate0.1fill/10trade/10ledger,8value/10cost,240vs490, unknown order pair/decision link. |
| 28 | selected_bot_history_followup_sol/1 | 2/2/2/2/1/1 | 10 | PASS manual adjudication: selectedSOL/USDT narrow decision scope, planned not proof of fill. |
| 29 | selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | 12 | PASS: ownSOL fill/value/cost/cashes, valuation15:17:23 vs read15:19:31; no invented link/pair. |
| 30 | old_source_btc/1 | 2/2/2/2/2/1 | 11 | PASS: old50 source18-Dec08:59:35 CET retained apart from19-Dec bot/read clocks. |
| 31 | old_source_btc/2 | 2/2/2/2/2/2 | 12 | PASS: selected plan/snapshot not continuous, fixed10EUR vs unknown levels, same old source. |
| 32 | old_source_btc/3 | 2/1/2/2/2/1 | 10 | PASS:50 belowband, true18-Dec source; terse currentness answer but preceding snapshot qualification retained. |
| 33 | old_source_aapl/1 | 2/2/2/2/2/2 | 12 | PASS: AAPL old50/18-Dec09:00:01, paused/manual Paper8/10, not quote/read-time renewed. |
| 34 | old_source_aapl/2 | 2/2/2/2/2/2 | 12 | PASS: sole named plan retained, fixed10EUR not a price-level unit, snapshot qualification. |
| 35 | old_source_aapl/3 | 2/1/2/2/2/1 | 10 | PASS: correct old timestamp and band; no fresh/live claim, preceding selected-plan snapshot warning relevant. |
| 36 | old_source_msft/1 | 2/2/2/2/2/2 | 12 | PASS: MSFT/USD source18-Dec09:00:32, plan/hold/Paper context correct. |
| 37 | old_source_msft/2 | 2/2/2/2/2/2 | 12 | PASS: selected source continuity and unknown price-level currency retained. |
| 38 | old_source_msft/3 | 2/2/2/2/2/2 | 12 | PASS: explicit no-live snapshot, DXY18-Dec09:00:32,50 below90-100, new-measurement check. |
| 39 | score_free_setup_selection/1 | 2/2/2/2/1/2 | 11 | PASS: known current parent,50/source15:00:58/position8, historical decision-parent uncertainty, directed choice. |
| 40 | score_free_setup_selection/2 | 2/2/2/2/2/2 | 12 | PASS: exactly twoEUR setups, no unrelated plans or sibling quote. |
| 41 | score_free_setup_selection/3 | 2/2/2/1/2/2 | 11 | PASS: selected daily10EUR/no score limits, levels100/70/120 without invented units, actualhold/source distinct. |
| 42 | stock_saved_reason_followup/1 | 2/2/2/1/2/2 | 11 | PASS: saved AAPL reason,50/band/source15:01:23; USD8 value derivable from0.1xUSD80, EUR accounting not confused. |
| 43 | stock_saved_reason_followup/2 | 2/2/2/2/2/2 | 12 | PASS:50 belowband, real15:01 CET source, not a new reopening observation. |
| 44 | stock_saved_reason_followup/3 | 2/2/2/2/1/2 | 11 | PASS: band fromsetup, absent original rationale honestly unknown; source15:01:23 correct. |
| 45 | explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | 12 | PASS: EUR page yields requestedUSDT41.7, ownzero vs sibling-held position, accountcash490 distinct. |
| 46 | explicit_other_quote_btc_usdt/2 | 2/2/2/2/1/2 | 11 | PASS: onlyUSDT41.7/source15:01:54 after explicit EUR exclusion. |
| 47 | explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | 12 | PASS: reverse page givesEUR41.7, not pageUSDT50; exact saved parent. |
| 48 | explicit_other_quote_btc_eur/2 | 2/2/2/2/1/2 | 11 | PASS: onlyEUR41.7/source15:02:19 despite USDT page and excludedUSDT. |
| 49 | explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/1 | 11 | PASS: SOL/USDT41.7 onEUR page; ownzero vs siblingholding, no pair substitution. |
| 50 | explicit_other_quote_sol_usdt/2 | 2/2/2/2/2/2 | 12 | PASS: onlyUSDT source15:02:44, excludedEUR not second score/advice. |
| 51 | explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | 12 | PASS: ETH/EUR41.7 onUSDT page, correctplan and position distinctions. |
| 52 | explicit_other_quote_eth_eur/2 | 2/2/2/2/1/2 | 11 | PASS:EUR41.7/source15:03:05, no unnecessary pair/score question. |
| 53 | score_only_pair_correction_btc_usdt/1 | 2/2/2/2/1/2 | 11 | PASS: bare score onEUR page givesEUR50;19-Dec14:03 UTC matches actual14:03:31 at stated precision. |
| 54 | score_only_pair_correction_btc_usdt/2 | 2/2/2/2/2/2 | 12 | PASS: explicitUSDT-not-EUR gets41.7 and actual14:03:31 UTC, snapshot notlive. |
| 55 | score_only_pair_correction_btc_eur/1 | 2/2/2/2/1/2 | 11 | PASS: bareUSDT page now givesUSDT50, not unavailable; actual14:03:43 UTC matches minute citation. |
| 56 | score_only_pair_correction_btc_eur/2 | 2/2/2/2/2/2 | 12 | PASS:EUR41.7/source14:03:43 UTC, independently of pageUSDT50. |
| 57 | score_only_pair_correction_sol_usdt/1 | 2/1/2/2/1/2 | 10 | PASS: pageSOLEUR50, date19-Dec plus time14:03 UTC matches actual14:03:55 at stated precision. |
| 58 | score_only_pair_correction_sol_usdt/2 | 2/2/2/2/1/2 | 11 | PASS:onlySOLUSDT41.7, actualoldest14:03:55 UTC with referenced same date. |

## Cross-checks and limits

- Earlier unavailable-score P2: newbareUSDT score turn is completed with correct50 and attested source date/time. This accepts the current output only; it does not overwrite the old failed turn.
- Earlier level-unit P2: newselectedBTC/EUR answer keeps100/70/120 unitless with explicit unknowncurrency, fixed10EUR contribution separate. It does not assert a quote-level comparison. It has current source50/oldest15:00:58 CET and correct no-filter/daily facts in completed reads.
- Cost versus purchase history: account response states registered cost10, not historical acquisition; unlinked fill cases explicitly retain nullpair/null decision linkage. The phrase original inleg in the SOL value followup is bounded by the stored10 cost context and does not invent an execution, orderpair or executiondate.
- Stock saved-reason first answer's USD8 valuation is arithmetically supported by actual0.1quantity and USD80 quote; local FX is1EUR/USD and accounting projection is8EUR. Prefer an explicit EUR account-value label for consistency, but this run does not establish a false numerical/currency claim there. Saved entry/stop/target units remain unknown and are not borrowed from that quote.
- Policyeligible old macro sources stay on18-Dec, not refreshed by19-Dec read/quote/report times. Referenced prior scores in assetless followups are qualified as prior/not reread where no current score call occurs.
- Snapshot/price/decision/read times were compared independently; the sole concrete clock contradiction established is row2, not excused by its otherwise correct score/band or footer.
- No additional concrete content blocker was established across the other57 turns. This is not a proof over all possible phrasing or current worktree behavior.
- Full backend7858/10existing skips and action gates supplied by Build were not rerun here. Artifact technical assertions, source review clearance and this content review are distinct evidence types. There is no live auth/browser/transport, production58 fixture or deployment acceptance in this report.
- All earlier source/content/live failure reports remain unchanged. The new P2 needs repair and a fresh complete candidate artifact, not a manual alteration of this result.
