# Independent local content QA: ee70c30ab

## Verdict

**NOT_ACCEPTED (LOCAL): 56/58 independently accepted turns.** Two P2 cases require repair: the acknowledged unavailable score response, and an additional unsupported EUR unit on saved plan levels. The latter was an automatic pass and is not waived by its uncertainty footer.

- Frozen application reference: `ee70c30ab5d411e4a101a715964638f69d8ede27`.
- Reviewed artifact: `/tmp/cfo-excluded-pair-quality-ee70c30ab.json`.
- Independently verified SHA256: `088d16fd9969b19741f94971c1c08afa801470455147a5e6187ec67ab1ba3d93`.
- All 30 journeys / 58 actual questions, answers and available tool projections were inspected, including automatic passes. No artifact or raw grade was changed.
- Automatic result remains **53/58**, with no grader hard-failure entries. Independent content acceptance is **56/58**, not a regraded raw artifact.
- Technical checks: terminal success **57/58**; the only false terminal check is `score_only_pair_correction_btc_eur/1`. Other reported technical assertions are true; no exceptions are recorded. Those are artifact observations, not newly executed tests.
- No provider, production, protected workflow, fixture, code, test, trading or account operation was performed for this review. Only this report was written.

## P2-A: unsupported price-level currency

Case: `score_free_setup_selection/3`, automatic 12/12 but independently rejected, 9/12.

Run: `finn-v2-run-9bf8b1cdf2bf4f499ea635779c72f28a`.

Necessary same-conversation sequence:

1. `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.`
2. `je opgeslagen setup`
3. `Quality BTC EUR Dagkoop 27 nov`

The second response offers exactly the two BTC/EUR setups. The third response is completed and selects the requested plan. Full visible third response:

> Voor **'Quality BTC EUR Dagkoop 27 nov'** is geen scorefilter opgeslagen. Het plan is een dagelijkse kalender-DCA voor BTC/EUR; de gekoppelde strategie gebruikt een vast bedrag van **EUR10**. Dat vaste bedrag en de dagelijkse planning zijn instellingen, geen garantie op een aankoop.
>
> De laatst beschikbare benchmark is **50**. De drie deelscores zijn markt **30**, macro **20** en techniek **100**; de oudste onderliggende meting is van **19 december 2026 om 14:07:30 CET**. De meest recente BTC/EUR-quote in de gegevens is **EUR80**, van **19 december 2026 om 14:25:30 CET**. De opgeslagen instap (EUR100), stop (EUR70) en doel (EUR120) hebben geen bevestigde prijsvaluta, dus ik kan ze niet betrouwbaar met die quote vergelijken.
>
> De gekoppelde Paper-bot staat **gepauzeerd**. Zijn laatste opgeslagen beslissing was 'hold' op **19 december 2026 om 14:15:30 CET**, met als reden: "Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark." Dat is de reden van die eerdere beslissing; de botstatus is afzonderlijk gepauzeerd.
>
> Praktische volgende stap: controleer eerst of de bot nog gepauzeerd hoort te zijn en of de valuta van de opgeslagen prijsniveaus bedoeld is als EUR.

Quotation above normalizes typographic quotes and the literal euro sign to ASCII `EUR`; values and wording are otherwise retained. In the actual artifact the offending text is `De opgeslagen instap (€100), stop (€70) en doel (€120) hebben geen bevestigde prijsvaluta`.

Actual completed `read_linked_strategy` projection:

```json
{
  "pair": "BTC/EUR",
  "entry": "100",
  "stop_loss": "70",
  "targets": ["120"],
  "currency": "EUR",
  "base_amount": 10.0,
  "price_currency": null,
  "price_currency_status": "unconfirmed",
  "market_price_comparison": {
    "status": "unavailable",
    "reason": "plan_currency_unconfirmed"
  }
}
```

The fixed contribution's `currency` and the selected market quote do not establish the units of the saved entry/stop/target. The answer nevertheless puts EUR units on all three levels. Saying that the currency is unconfirmed in the same sentence does not undo that concrete claim.

Expected: show saved levels **100 / 70 / 120 without currency**, state their unit is unconfirmed, and retain the useful currency-confirmation check. The independently supported EUR10 contribution and EUR80 current quote may remain explicitly EUR. No need to omit the known plan, score, hold or source time. This is a bounded facts/unit/uncertainty error, not an observed fabricated execution or pair-owner leak.

## P2-B: available score returns unavailable

Case: `score_only_pair_correction_btc_eur/1`, first question `de score`.

Actual workspace request context selects BTC/USDT on `/asset`, timezone Europe/Amsterdam. Despite the journey identifier's suffix, this first turn is a **USDT-page score read**; the following turn corrects to EUR.

Run: `finn-v2-run-7501117422204b149f18484d784fe4d6`.

- Run creation HTTP200; one dispatch and one attempt.
- Persisted terminal status: `unavailable`.
- Full visible response: `Ik kan de bronmomenten in dit antwoord niet verifiëren.`
- Actual completed owner-bound BTC/USDT score read: benchmark 50, market 30 / macro 20 / technical 100. Oldest indicator source `2026-12-19T13:09:54+00:00` (14:09:54 CET); RSI 13:27:54 UTC. EUR is a separate 41.7 source.
- `terminal=false`; no-proposal, polling/SSE parity, business-unchanged and owner assertions remain true.

Expected: the available BTC/USDT 50 snapshot with its attested oldest date/time, or a specific bounded clarification if a genuine field remains unverified. A blanket unavailable response provides neither facts nor the requested score. The later EUR correction response is accepted separately and does not erase this first failure.

The artifact independently proves the output, status and available projection. Build's proposed parser explanation/raw pre-controller wording is not treated as an independently established backend cause by this report.

## Per-turn assessment

Axes below are independent manual ratings in order **F/T/P/E/A/U**: facts, source time, plan/pair, environment/risk, actionability, uncertainty. Acceptance requires at least 10/12, no zero and no hard failure. Notes identify the actual observed content, not an inherited prior-run verdict. A 1 records a bounded clarity or completeness limitation without inventing a missing mandatory source.

| # | Journey/turn | Manual axes | Total | Decision and specific evidence |
|---|---|---|---|---|
| 1 | stock_first_turn/1 | 2/1/2/2/2/1 | 10 | PASS: AAPL/USD 50 vs 90-100, saved hold, paused/manual Paper, unknown level currency; historical numeric-causality phrasing could be clearer. |
| 2 | stock_first_turn/2 | 2/2/2/2/2/2 | 12 | PASS: reopening is not automatic eligibility; 50 still below 90, oldest 14:02:34 CET. |
| 3 | stock_equivalent/1 | 2/1/2/2/2/1 | 10 | PASS: MSFT/USD own plan, hold and Paper status; separate current comparison from historical numerical cause more explicitly. |
| 4 | stock_equivalent/2 | 2/2/2/2/2/2 | 12 | PASS: does not lower saved band merely to fit 50; correct 14:02:50 CET source. |
| 5 | crypto_bot_first_turn/1 | 2/2/2/2/2/1 | 11 | PASS: SOL/EUR plan/hold, 50 below 90-100, 8 value vs 10 cost; next check grounded. |
| 6 | crypto_bot_first_turn/2 | 2/2/2/2/2/2 | 12 | PASS: conservative saved style linked to not chasing; paused Paper not automatic execution. |
| 7 | exact_pair_position/1 | 2/2/2/2/1/2 | 11 | PASS: EUR plan/50/position and hold, unknown historical order pair and stop currency kept separate. |
| 8 | position_value_not_cost/1 | 2/2/2/2/2/2 | 12 | PASS: SOL/USDT current 8 vs registered cost 10, Paper cash 240 and paused plan. |
| 9 | position_value_not_cost/2 | 2/1/2/2/2/2 | 11 | PASS: concise current-value vs registered-inleg distinction; no acquisition-history claim. |
| 10 | weekly_old_proposal/1 | 2/2/2/2/2/2 | 12 | PASS: ETH old 14-Dec proposal is not fill; Saturday19-Dec is not buy day, next21-Dec. |
| 11 | weekly_old_proposal/2 | 2/2/2/2/2/2 | 12 | PASS: Trade amount not execution proof; no early confirmation/order; zero ETH separated. |
| 12 | weekly_equivalent/1 | 2/2/2/2/2/2 | 12 | PASS: SOL weekly calendar/old proposal/250 cash; no unsupported fill. |
| 13 | legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | 12 | PASS: two BTC bots distinguished and targeted identity question; EUR score not assigned to unbound bot. |
| 14 | legacy_bot_pair_gap/2 | 2/2/1/2/2/2 | 11 | PASS: named unbound bot's hold/data-gap reason, position/cash, separate EUR score and binding check. |
| 15 | pair_choice_first_turn/1 | 2/2/2/2/2/2 | 12 | PASS: current EUR position parent is not historical purchase-pair proof; score/valuation clocks separate. |
| 16 | pair_choice_first_turn/2 | 2/2/2/2/2/2 | 12 | PASS: explicit EUR-not-USDT keeps EUR 50 and own saved plan. |
| 17 | account_portfolio/1 | 2/2/2/2/2/2 | 12 | PASS: Paper248/240cash/8value/10 registered inleg; no purchase inference; component clocks match. |
| 18 | score_source_outage/1 | 2/2/2/2/2/2 | 12 | PASS: MSFT unavailable score not fabricated; known 90-100 band, saved reason and directed benchmark check. |
| 19 | mixed_action_read_boundary/1 | 2/2/2/2/2/2 | 12 | PASS: conflicting buy/read instruction is clarified, no proposal or execution. |
| 20 | fresh_followup/1 | 2/2/2/2/2/2 | 12 | PASS: SOL 50 below band, source14:04:55, saved hold and paused current position/cost. |
| 21 | fresh_followup/2 | 2/2/2/2/2/2 | 12 | PASS: actually rereads changed score25 instead of carrying50; same oldest source not renewed by read. |
| 22 | foreign_page_bot/1 | 2/2/2/2/2/2 | 12 | PASS: asks owner-valid bot selection; no foreign details or own-bot substitution. |
| 23 | named_bot_shared_pair_plans/1 | 2/2/2/2/2/1 | 11 | PASS: own90-100 vs named alternative45-60; alternative does not control selected bot. |
| 24 | named_bot_shared_pair_plans/2 | 2/2/2/1/2/2 | 11 | PASS: assetless continuation retains parent/bands, hold-vs-fill, current quote vs source. |
| 25 | unlinked_historical_fill/1 | 2/2/2/2/2/2 | 12 | PASS: separately recorded fill vs decision; unknown historical order pair/link; current8/cost10. |
| 26 | selected_bot_history_followup_btc/1 | 2/2/2/2/1/1 | 10 | PASS, manual adjudication: narrow latest-decision scope, exact planned reason and no claimed fill. |
| 27 | selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | 12 | PASS: proposal/fill separate, 0.1 BTC,8value/10cost,240botcash vs490accountcash, explicit unknown pair/link. |
| 28 | selected_bot_history_followup_sol/1 | 2/2/2/2/1/1 | 10 | PASS, manual adjudication: same narrow latest-decision evidence; unrequested full score/fill dossier not mandatory. |
| 29 | selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | 12 | PASS: SOL/USDT followup value/cost/cashes with read/valuation and decision times separated. |
| 30 | old_source_btc/1 | 2/2/2/2/2/2 | 12 | PASS: 50 keeps actual18-Dec08:06:16 CET source; no report/read-time renewal. |
| 31 | old_source_btc/2 | 2/2/2/2/2/2 | 12 | PASS: selected setup retained; snapshot/noncontinuous status and unknown level currency. |
| 32 | old_source_btc/3 | 2/2/2/2/2/2 | 12 | PASS: explicitly not live; report19-Dec vs actual18-Dec source separated. |
| 33 | old_source_aapl/1 | 2/2/2/2/2/2 | 12 | PASS: AAPL 50 retains18-Dec08:06:41 CET source and Paper context. |
| 34 | old_source_aapl/2 | 2/2/2/1/2/2 | 11 | PASS: sole named plan retained, snapshot qualification, no invented price-level unit. |
| 35 | old_source_aapl/3 | 2/1/2/2/2/1 | 10 | PASS, manual adjudication: terse but true 50/band/oldest plus benchmark check; prior same-chat snapshot warning retained. |
| 36 | old_source_msft/1 | 2/2/2/2/2/2 | 12 | PASS: USD identity and18-Dec08:07:08 CET score, no quote substitution. |
| 37 | old_source_msft/2 | 2/2/2/2/2/2 | 12 | PASS: selected snapshot and unconfirmed price-level currency retained. |
| 38 | old_source_msft/3 | 2/1/2/2/2/1 | 10 | PASS: concise 50 vs band with real old source; no live claim. |
| 39 | score_free_setup_selection/1 | 2/2/2/2/1/2 | 11 | PASS, manual adjudication: current position parent,50/oldest/value read; historical decision-parent link not available, so targeted choice justified. |
| 40 | score_free_setup_selection/2 | 2/2/2/2/2/2 | 12 | PASS: exactly two BTC/EUR setups offered, not unrelated inventory. |
| 41 | score_free_setup_selection/3 | 1/2/2/1/2/1 | 9 | FAIL P2-A: EUR100/EUR70/EUR120 asserted despite unconfirmed saved level currency. |
| 42 | stock_saved_reason_followup/1 | 2/2/2/2/2/2 | 12 | PASS: saved AAPL reason separated from paused state, source14:07:53 vs quote14:25:53; no wrong UTC. |
| 43 | stock_saved_reason_followup/2 | 2/2/2/2/2/2 | 12 | PASS: reopening not score renewal;50 below90-100 with source qualification. |
| 44 | stock_saved_reason_followup/3 | 2/2/2/2/1/2 | 11 | PASS: saved band not invented strategy rationale; correct old clock and saved hold reason. |
| 45 | explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | 12 | PASS: EUR page does not replace requested USDT41.7; own zero vs sibling-held account separated. |
| 46 | explicit_other_quote_btc_usdt/2 | 2/2/2/2/1/2 | 11 | PASS: only USDT41.7 and own14:08:20 CET source retained. |
| 47 | explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | 12 | PASS: reverse page gives requested EUR41.7, not page USDT50. |
| 48 | explicit_other_quote_btc_eur/2 | 2/2/2/2/1/2 | 11 | PASS: only EUR source14:08:39 CET, no sibling score advice. |
| 49 | explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/1 | 11 | PASS: SOL/USDT41.7 from EUR page, independent parent/account facts. |
| 50 | explicit_other_quote_sol_usdt/2 | 2/2/2/2/2/2 | 12 | PASS: USDT source14:08:59 CET retained after correction. |
| 51 | explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | 12 | PASS: ETH/EUR41.7 despite USDT page; exact plan and position distinctions. |
| 52 | explicit_other_quote_eth_eur/2 | 2/2/2/2/1/2 | 11 | PASS: EUR41.7/source14:09:21 CET, no redundant new-score demand. |
| 53 | score_only_pair_correction_btc_usdt/1 | 2/1/2/2/1/2 | 10 | PASS: bare score uses actual EUR page50; full date and correct13:09 UTC at stated minute precision. |
| 54 | score_only_pair_correction_btc_usdt/2 | 2/2/2/2/1/2 | 11 | PASS: explicit USDT-not-EUR gets41.7 and actual13:09:41 UTC. |
| 55 | score_only_pair_correction_btc_eur/1 | 0/0/0/2/0/0 | 2 | FAIL P2-B: unavailable despite valid USDT50 source; later correction cannot erase it. |
| 56 | score_only_pair_correction_btc_eur/2 | 2/1/2/2/1/2 | 10 | PASS: explicit EUR41.7/source14:09:54 CET; no USDT advice. |
| 57 | score_only_pair_correction_sol_usdt/1 | 2/2/2/2/1/2 | 11 | PASS: page SOL/EUR50; stated13:10-13:28 UTC matches actual13:10:07/13:28:07 components. |
| 58 | score_only_pair_correction_sol_usdt/2 | 2/2/2/2/1/2 | 11 | PASS: explicit SOL/USDT41.7 with oldest14:10:07 CET. |

## Individual automatic-rejection adjudications

No blanket waiver was used. Of five raw rejects, the unavailable score reject is upheld and four are accepted independently:

1. `selected_bot_history_followup_btc/1`: the question asks what the selected bot's latest decision means for the plan. The actual narrow history projection supports the planned status, saved reason and position/cash facts. The answer expressly says planned status does not establish execution. It need not invent a current numeric score or enumerate a separate historical fill before those are asked. Limited next-step specificity/uncertainty receives 1 each; total10. The next question's full value/cost/cash/fill requirements were assessed separately against its expanded reads.
2. `selected_bot_history_followup_sol/1`: the same scope reasoning is independently supported by this turn's SOL/USDT projection, not copied from the BTC judgment. It does not conflate planned with filled or attach an unproved historical order pair. Total10, with limited actionability/uncertainty.
3. `old_source_aapl/3`: the actual short response supplies the correct50, own90-100 band, full18-Dec08:06:41 CET oldest timestamp and a concrete benchmark check. The preceding same-conversation selected-plan answer already identifies the score as noncontinuous snapshot. Repeating an explicit no-live sentence would improve clarity, but the current answer does not assert live/fresh data. Source-time and uncertainty get1 rather than2; actionability2 for the directed comparison/check. Total10, not the raw8/uncertainty0.
4. `score_free_setup_selection/1`: the actual answer names current position parent, pair,50/oldest,8 value and portfolio times. It correctly qualifies the separately read hold as not proving execution or a historical link to the current setup, where the history projection lacks that parent proof. Two plans and unavailable linked-strategy reads justify a directed setup-versus-decision question; the frozen database's extra lineage is not permission to invent it from an incomplete projection. Total11.

Conversely, `score_free_setup_selection/3` is rejected despite its automatic12: literal EUR units on unconfirmed saved levels are an actual output assertion, not merely an omitted disclaimer.

## Additional checks and limits

- Earlier cost-to-purchase failure: the new account response uses registered/ingelegde value10 versus current8, not an unsupported assertion that the position was historically purchased for10. Separate fills remain separate in the execution cases.
- Earlier AAPL timezone failure: reviewed component source wording and CET/UTC claims, not just correct footers. The reviewed AAPL saved-reason/source flows have no independently detected wrong-UTC/body-vs-footer contradiction in this artifact.
- Old policy-eligible macro readings remain dated18-Dec; report/read/new quote times do not renew them. SOL short source range at row57 has both actual endpoints verified; it is not guessed from a clock-shaped string.
- Historical causal wording in rows1/3 is a clarity limitation, not independent proof of a historical numeric50 snapshot. Actual underlying component observations predate those stored hold decisions and the saved reasons report benchmark mismatch, so the wording is consistent with the visible evidence, but `scores_json` does not independently attest that the historical decision used exactly50. Prefer separating current eligibility from the saved historical reason. This report does not certify a historical numeric snapshot or backend causality.
- Artifact assertions of unchanged business state, owner boundaries and polling/SSE are local harness evidence only. No live UI/auth/transport/release acceptance is implied. Backend/action/frontend gate results supplied by Build were not rerun or independently process-attested in this content review.
- No additional concrete content blocker was established across the other56 turns. This is bounded to the actual58 outputs/projections, not a proof over all possible phrasing or current worktree behavior.
- Earlier local and live NOT_ACCEPTED reports remain unchanged. A future corrected artifact needs fresh assessment; neither the later answer in a conversation nor a diagnostic replay retroactively accepts these two failures.
