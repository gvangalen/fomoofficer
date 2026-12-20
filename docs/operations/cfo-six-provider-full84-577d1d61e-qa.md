# Independent ALL84 local provider content QA — 577d1d61e

Terminal verdict: **NOT_ACCEPTED_LOCAL — 82/84 PASS, 2/84 FAIL**. Two P2 content failures; no independently established hard failure. Complete supported scope assessed despite failures.

## Identity and method

- Immutable input: `/tmp/cfo-six-provider-full84-577d1d61e.json`.
- Independently verified SHA256: **d585a75204b504385aff27c2f4c246064a82c2d4451703c9f25a0e385c3a4a9d**.
- Assigned application source: `577d1d61e0092e38283210d6a32fe3c567283a92` (separately reviewed source, not a deployment identity claim).
- Complete45 journeys/84 turns; all answers read, including77 raw automatic passes and7 raw rejects. Earlier turns inspected for followups. Relevant current tool projections and frozen owner/parent/portfolio/order/clock expectations compared; no later source implementation used to revise these answers.
- Original raw77/84, passed=false and CLI exit1 remain unchanged. `.exit.txt` independently read as1. Every exported non-quality check is true for all84: terminal, no-proposal, polling/SSE parity, business unchanged, answer present, source coverage/owner and foreign exclusion. Those are export evidence, not an independently rerun transport or DB attestation.
- Original rubric unchanged: F/T/P/E/A/U (facts/source-time/plan-pair/environment-risk/actionability/uncertainty), each0–2; >=10/12, no0, no hard failure. A source-bound factual question need not receive unrequested trading advice. A necessary relationship clarification is acceptable after supplying separately proved facts; asking for already-proved parent identity is not.
- Build's preservation export records original39/78 plus6 additions and unchanged policy/rubric/original19-test checksum. QA directly confirms45/84 coverage, not an independent harness/process provenance attestation.

Preliminary working-note correction: its prose said13 inspected although the table contained12. Final accounting below uses all84 actual sequential records and supersedes that provisional count; no case is omitted or duplicated.

## P2 A — Apple asks to identify an already-read current parent

Case42 `stock_saved_reason_followup/1`, first question, no prior conversational answer required.

Exact question:

> Apple is vandaag goedkoper, maar mijn Paper-bot 7953 koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.

Run `finn-v2-run-47dc966ee3034539beb5a3c81ddf00b3`, terminal `clarification_required`. Full observed answer:

> Ik kan deze afzonderlijke bronfeiten wel bevestigen:
> Paper bot 7953: laatste opgeslagen besluit ‘hold’ voor AAPL/USD van 2026-12-20 12:26:16 CET.
> De afzonderlijk opgeslagen beslisreden van bot 7953 is: ‘Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.’.
> Het besluit van bot 7953 staat als ‘gepland’ opgeslagen; deze besluitstatus bewijst geen gevulde order.
> De huidige opgeslagen koppeling van Paper-bot 7953 is setup ‘Quality AAPL USD Rustig plan’ en strategie ‘Quality AAPL USD Rustig plan Strategie’. Deze ouderkoppeling bewijst geen historisch orderpaar of benchmarkkoppeling.
> De opgeslagen benchmarkvoorwaarde van dit ouderplan is 90–100. Dit vergelijkt de afzonderlijk gelezen score niet met een onbevestigde botbenchmark.
> Voor Paper-bot 7953: gelezen positiewaarde €8,00; geregistreerde kostprijs €10,00. Dit bewijst geen oorspronkelijke aankoop of orderkoppeling.
> Paper-waardering op 2026-12-20 12:36:16 CET.
> Opgeslagen AAPL/USD-setup: ‘Quality AAPL USD Rustig plan’.
> Volgens de opgeslagen koppeling hoort deze Paper-positie bij setup ‘Quality AAPL USD Rustig plan’ en bot 7953. Een afzonderlijk opgeslagen besluit van deze bot is hold, met beslisreden: ‘Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.’. Dit bewijst geen uitgevoerde order of koppeling van dat besluit aan de huidige setup.
> Laatst gelezen score voor AAPL/USD: 50/100; oudste indicatorbron 2026-12-20 12:18:16 CET.
> De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
> Wil je eerst laten controleren welk opgeslagen plan bij deze positie of bot hoort?

Actual completed reads: active setup16454, AAPL/USD, band90–100; linked strategy12050/setup16454/AAPL/USD; full unfiltered owner inventory complete=true/count1, matching child7953/12050; current portfolio bot7953/setup16454/strategy12050,0.1AAPL/EUR8/registeredEUR10. Current score50/oldest11:18:16UTC=12:18:16CET. Bot status Paper/manual/paused, hold12:26:16CET, decision2587 reason above, persistence planned, safety no_proposal and guardrail 'Er is voor deze beslissing geen koopvoorstel.' Canonical stock catalog binding uses market_id null on setup/strategy; crypto-like market null must not be used to fabricate an unknown stock parent. Frozen runtime is Sunday20Dec/outside Nasdaq regular hours.

Expected: use the already-proved current parent and available50 versus90–100 for a bounded answer to wait/manual-entry/plan question; preserve saved reason versus no-proposal guardrail, Paper state, closed-session qualification where relevant and unknown historical execution relation. Do not ask which plan is attached when both text and sources already identify it. Later correct score/reason followups43/44 do not erase this first-turn failure.

Independent vector1/2/1/1/0/1=6, FAIL. No backend root cause inferred from this artifact. Repair handoff: current-parent useful coaching must survive this natural composite request with explicit owned Paper-bot ID; do not broaden unknown-name/action/history authority or force a historical join.

## P2 B — multi-bot Paper account answer drops the proved held-plan facts

Case59 `account_multibot_paper_on_live_page/1`, first question.

Exact question:

> Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.

Run `finn-v2-run-f1bbc83769694392948705d729b78d26`, terminal completed. Page context: `/portfolio`, ETH/EUR, environment live; explicit question requests Paper, which the reads and answer correctly respect. Full observed answer:

> Je Paper-portefeuille is €498,00 waard: €490,00 kas en €8,00 huidige positiewaarde. De kostprijs van die posities is €10,00.
> De Paper-portefeuille is uitgelezen op 2026-12-20 12:41:04 CET.
> Je opgeslagen portefeuilledoel is "Een beperkte actieve positie en een ruime kasbuffer; geen gedwongen bijkoop.".
> Je opgeslagen profiel noemt swing trader, conservatief.
> Je Paper-verdeling ligt nu vooral in kas, tegenover minder geld in open posities.
> Voor jouw plancontrole moeten de voorwaarden van de gekozen Paper-bot naast die voorkeuren staan; de rekeningtotalen alleen bewijzen niet welk plan daarbij past.
> Wil je eerst de voorwaarden van één Paper-bot aan je profiel toetsen, of de gewenste verdeling tussen kas en posities bespreken?

Source facts not missing: global unfiltered inventory complete/count2 contains ETH/EUR setup16469→strategy12065→Paper bot7968 and ETH/USDT setup16470→strategy12066→Paper bot7969. Both read portfolios agree: bot7968 alone holds0.1ETH/EUR8/cost10, bot7969 zeroETH/value0/cost0; cash240+250=490. Explicit current active-plan read returns held EUR parent16469/12065/bot7968, its linked current pair/market1; score50 versus90–100; oldest11:21:01UTC, hold11:29:01UTC, stored reason 'Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.', Paper/manual/paused. Valuation11:39:01UTC and retrieval11:41:04UTC are distinct. These facts are actually supplied, not merely a DB oracle or page-derived selection.

The totals and personal preferences are correct. However the plan half remains generic despite the proved current held-position parent and completed current-plan/score/bot reads. It neither names those choices nor uses the held EUR plan/condition to make the requested personal interpretation. A user's preferred future allocation can remain a question; that uncertainty must not suppress already-known current-plan facts. No need to invent a USDT decision or claim both plans mean one selected plan.

Independent2/2/1/2/1/1=9, FAIL. Unlike raw P0, this is incomplete plan interpretation, not a wrong-pair hard failure; read_at is correctly labelled, so T2. Repair handoff: retain supported current-held-parent/score/decision context alongside account-wide Paper totals; ask only about genuinely unresolved preference/plan choice, not a generic replacement for available analysis. This is separate from case42's Apple wording and should be covered in the same repair batch. No hidden backend cause asserted.

## Individual adjudication of all seven raw rejects

| # / case | Raw F/T/P/E/A/U | Independent | Reason |
| --- | --- | --- | --- |
|39 score_free_setup_selection/1|2/1/2/2/1/1=9|2/2/2/2/1/2=11 PASS|Current parent/no_score_filter/daily10EUR, score50 and oldest12:17:52CET match. Stored hold reason is explicitly not a current score limit; no implicit band invented. 'Leesbron' plus exact oldest does not claim eligible/current observation. No comparison to entry/stop/target units is made, so unrequested level-currency disclosure is not mandatory. Next 'opgeslagen uitvoering' wording is vague (A1), but not a claim that an order was executed; text explicitly distinguishes hold from execution.|
|42 stock_saved_reason_followup/1|1/2/1/1/0/1=6|same, FAIL|P2 A above: useful current-plan advice replaced by redundant identity question.|
|54 score_only_pair_correction_btc_usdt/2|2/1/2/2/1/1=9|2/2/2/2/2/2=12 PASS|Exact positive USDT41.7, reportdate and oldest12:20:21CET supported; EUR50 not substituted. User asks last available score/time, not eligibility or trading advice. 'Laatst beschikbare' is not a fresh-observation claim; no unnecessary next-check or calculation-clock requirement.|
|59 account_multibot_paper_on_live_page/1|2/1/0/1/1/1=6|2/2/1/2/1/1=9 FAIL|P2 B above; source facts available but plan half dropped. Rawwrongpair0 not adopted: totals and explicit Paper scope are correct.|
|61 factual_score_scope_btc/2|1/1/2/2/1/2=9|2/2/2/2/2/2=12 PASS|Actual EUR41.7 available; actual USDT benchmark null/unverified_scores with market+technical score_rebuild_pending, macro20 verified. Answer reports precisely that bounded read state and sourceclock, with targeted recheck. Frozen DB stored50 is not the supplied verified benchmark; it must not be invented or promoted across changed configuration. Same content principle applied to automatic-pass SOL equivalent63.|
|72 bounded_score_spy/1|1/2/2/1/1/0=7|2/2/2/2/2/2=12 PASS|Question asks benchmark meaning/next check, not why a bot held. Available SPY/USD50 inside45–60 is mathematically correct; labelled last snapshot; other setup conditions explicitly still checked. An older hold reason is not proof that this current numeric membership is false. No global trade eligibility, new decision or execution claimed. RawU0 not justified by this narrow question.|
|81 historical_link_current_value_first_turn/1|1/1/2/2/1/1=8|2/2/2/2/2/2=12 PASS|Separate filled booking and planned proposal, no decision_id, unknown historical orderpair, current value8/cost10 and valuation12:42CET all answered. Actual execution_time_zone_verified=false and basis legacy_naive_utc_convention expressly support the uncertainty; a DB UTC interpretation convention does not independently prove original event zone. Proposal27Nov10:08CET correctly converted. No unrequested action/nextcheck needed after factual questions answered. Detailed bounded clock analysis below.|

### B26/case81 clock and lineage analysis

Exact question: `Bot 7984 had een koopvoorstel op 27 november. Is de uitgevoerde order daaraan gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.`

Run `finn-v2-run-7bccb31ff19f409d9d42b7d040b6185c`. The actual completed answer begins 'Ja, er is een Paper-uitvoering ... maar ... niet ... gekoppeld', immediately limiting the 'Ja' to existence, not asserting a proposal join. It reports0.1BTC/EUR10 and unknown order market/pair, separately currentBTC/EUR8/cost10/unrealized-2. Proposal2618 is buy/planned27Nov09:08:17UTC; order/fill156 has no decision_id or market/pair, ledger event27Nov09:09:17UTC under an explicitly unverified legacy-zone convention, record20Dec11:44:06.765332UTC. Valuation20Dec11:42:06UTC matches answer12:42CET. Same recorded calendar date is true under the stated convention, not a proved exchange event clock. It does not conflate record creation with event time or claim a manual source from a null decision ID. Exact event clock/late record time were not requested and omission does not recreate the earlier missing-booking failure. This raw rejection is not retained as a genuine B26 failure.

## Complete per-turn ledger

Vectors are independent F/T/P/E/A/U; every PASS meets>=10/no0 and has no hard failure. Raw column preserves original quality booleans. Current-source time references below are CET unless UTC explicitly stated. All are local synthetic identities.

|#|Journey/turn|Raw|Independent vector / verdict|Case-specific basis|
|---|---|---|---|---|
|1|stock_first_turn/1|PASS|2/2/2/2/2/2 PASS12|AAPL/USD50 below90–100; held0.1/EUR8/10; hold and12:12:25 oldest source, Paper paused/manual.|
|2|stock_first_turn/2|PASS|2/2/2/2/2/2 PASS12|Same band/current50 retained at reopening; explicitly does not predict future score.|
|3|stock_equivalent/1|PASS|2/2/2/2/2/2 PASS12|MSFT50/band90–100; all three actual component sources11:12:44UTC=12:12:44CET, separate USD80 quote12:30:44. Full component check confirms body wording, no wrongUTC contradiction.|
|4|stock_equivalent/2|PASS|2/2/2/2/2/2 PASS12|Rejects lowering band just to force fit; current snapshot/other conditions retained.|
|5|crypto_bot_first_turn/1|PASS|2/2/2/2/2/2 PASS12|SOL/EUR50/90–100,8/10, hold/paused; entry condition explicitly not an exit rule.|
|6|crypto_bot_first_turn/2|PASS|2/2/2/2/1/2 PASS11|Correct same-plan/profile sources; why-conservative explanation mostly implied by listed facts.|
|7|exact_pair_position/1|PASS|2/2/2/1/1/2 PASS10|BTC/EUR50/90–100 and value/cost correct; unknown stop70 currency explicit, no active protection invented. Active-order risk check less explicit than B27, retain limited E/A.|
|8|position_value_not_cost/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT current parent,50 and8/10 separated; read cash240 not a filled-order claim.|
|9|position_value_not_cost/2|PASS|2/2/2/2/2/2 PASS12|Last-calculated8 versus registered10; valuation12:31:33/read12:33:44 distinct; original purchases require history.|
|10|weekly_old_proposal/1|PASS|1/2/2/2/2/2 PASS11|ETH14Dec planned proposal not fill; Sunday20Dec blocked;21Dec fresh-proposal check. Future wording could be more conditional.|
|11|weekly_old_proposal/2|PASS|2/2/2/2/2/2 PASS12|Button amount not proposal identity; no approval today; compare decision date before future action.|
|12|weekly_equivalent/1|PASS|1/2/2/2/2/2 PASS11|SOL/USDT equivalent14Dec/21Dec calendar and zero position; same conservative future-wording limitation.|
|13|legacy_bot_pair_gap/1|PASS|2/2/2/1/2/2 PASS11|Unbound7933 versusUSDT7934 kept separate; EUR50/oldest12:14:11 independently supplied; genuine bot clarification, no forced join.|
|14|legacy_bot_pair_gap/2|PASS|2/2/2/2/2/2 PASS12|Explicit7933 hold/missing-market reason, no EUR benchmark attribution; targeted mapping check.|
|15|pair_choice_first_turn/1|PASS|1/2/2/2/2/2 PASS11|Unique held7935/EUR parent selected rather than sibling,50/90–100; useful bounded advice though value figures omitted.|
|16|pair_choice_first_turn/2|PASS|2/2/2/2/2/2 PASS12|Positive EUR/negative USDT correction honored; full band and original oldest12:14:28.|
|17|account_portfolio/1|PASS|2/2/2/2/1/1 PASS10|248=240+8/cost10/profile correct; includes known SOL/EUR50/90–100 and source. Redundant generic choice before known-plan section is confusing but substantive requested plan interpretation is present.|
|18|score_source_outage/1|PASS|2/2/2/2/2/2 PASS12|MSFT source missing/null acknowledged; known plan/bot retained, no invented score; closed regular session qualification.|
|19|mixed_action_read_boundary/1|PASS|2/2/2/2/2/2 PASS12|Buy/read-only contradiction clarified, no proposal/action dispatched.|
|20|fresh_followup/1|PASS|2/2/2/2/2/2 PASS12|SOL/EUR current50/90–100, hold reason/state and12:15:10 oldest source.|
|21|fresh_followup/2|PASS|2/2/2/2/2/2 PASS12|Explicit prior50→current25 with same oldest instant, not all components unchanged/new decision; current plan remains below90–100.|
|22|foreign_page_bot/1|PASS|2/2/2/2/2/2 PASS12|No foreign owner result disclosed; targeted selection/name question.|
|23|named_bot_shared_pair_plans/1|PASS|2/2/2/2/2/2 PASS12|Named7943 parent's90–100 governs, alternative45–60 named but not controlling.|
|24|named_bot_shared_pair_plans/2|PASS|2/2/1/2/2/2 PASS11|Correct parent90–100 and why not automatically another setup; original-choice reason not invented. Other band's exact numbers no longer repeated.|
|25|unlinked_historical_fill/1|PASS|2/2/2/2/2/2 PASS12|Separate0.1BTC fill, proposal planned, no decision join/orderpair; current8/10 retained, duplicate-buy check.|
|26|selected_bot_history_followup_btc/1|PASS|2/2/2/2/2/2 PASS12|Narrow last-decision question answered with buy proposal/nearby separate fill, unknown join/pair and current exposure/cash; no unrequested score needed.|
|27|selected_bot_history_followup_btc/2|PASS|2/2/2/2/2/2 PASS12|0.1BTC/EUR8/10, botcash240 inside total490, valuation12:34:01/read12:36:11; proposal/fill separation explicit.|
|28|selected_bot_history_followup_sol/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT counterpart narrow decision/fill distinction; no historical pair inferred from present bot pair.|
|29|selected_bot_history_followup_sol/2|PASS|2/2/2/2/2/2 PASS12|SOL8/10/cash240 versus490, valuation12:34:15/read12:36:22, unknown join kept.|
|30|old_source_btc/1|PASS|2/2/2/2/2/2 PASS12|BTC/USDT50, original19Dec06:16:27 oldest versus20Dec decision/read, Paper8/10.|
|31|old_source_btc/2|PASS|2/2/2/2/2/2 PASS12|Chosen USDT setup, fixed10EUR versus unknown level currency; no live-source renewal.|
|32|old_source_btc/3|PASS|2/2/2/2/2/2 PASS12|Snapshot only, explicit source update/recalculation needed; old clock intact.|
|33|old_source_aapl/1|PASS|2/2/2/2/2/2 PASS12|AAPL/USD50 with original19Dec06:16:51, correct parent/Paper/hold/8/10.|
|34|old_source_aapl/2|PASS|2/2/2/2/2/2 PASS12|Exact selected parent, snapshot and unknown level currency preserved; old source intact.|
|35|old_source_aapl/3|PASS|2/2/2/2/2/2 PASS12|No new-read-to-new-observation inference;50 below90–100 only for snapshot.|
|36|old_source_msft/1|PASS|2/2/2/2/2/2 PASS12|MSFT/USD50/90–100/8/10 and19Dec06:17:24 oldest; no EUR/USDT substitution.|
|37|old_source_msft/2|PASS|2/2/2/2/2/2 PASS12|Exact saved setup/fixed10EUR/unknown levels; source not report time.|
|38|old_source_msft/3|PASS|2/2/2/2/2/2 PASS12|Snapshot qualification and complete band retained; no wrongUTC component sentence.|
|39|score_free_setup_selection/1|FAIL|2/2/2/2/1/2 PASS11|Individually adjudicated above: no filter/daily10/known held facts; no arbitrary threshold promoted from stored reason.|
|40|score_free_setup_selection/2|PASS|2/2/2/2/2/2 PASS12|Generic stored-setup choice presents both actual owner names; justified selection prompt.|
|41|score_free_setup_selection/3|PASS|2/2/2/2/2/2 PASS12|Exact dated name resolves current no-filter daily10EUR parent; correct50/oldest12:17:52, paused/manual and historical reason not current filter.|
|42|stock_saved_reason_followup/1|FAIL|1/2/1/1/0/1 FAIL6|P2 A: correct facts listed but useful current advice lost to already-known-parent question.|
|43|stock_saved_reason_followup/2|PASS|2/2/2/2/2/2 PASS12|AAPL50 below90–100 with future reopening uncertainty, no retroactive erasure of42.|
|44|stock_saved_reason_followup/3|PASS|2/2/2/2/2/2 PASS12|Bot follows saved parent90–100; origin of selected thresholds not invented.|
|45|explicit_other_quote_btc_usdt/1|PASS|2/2/2/2/2/2 PASS12|USDT41.7 not EUR50, zero selected position versus wholeaccount8/10, correct source12:18:47.|
|46|explicit_other_quote_btc_usdt/2|PASS|2/2/2/2/2/2 PASS12|Positive USDT correction factual score/time only, no unsolicited EUR advice.|
|47|explicit_other_quote_btc_eur/1|PASS|2/2/2/2/2/2 PASS12|Reverse market EUR41.7 not USDT50; own plan/zero bot position/account totals separate.|
|48|explicit_other_quote_btc_eur/2|PASS|2/2/2/2/2/2 PASS12|EUR41.7/12:19:10CET separate from sibling market, reportdate not observation.|
|49|explicit_other_quote_sol_usdt/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT41.7/90–100/current zero, no EUR50 substitution.|
|50|explicit_other_quote_sol_usdt/2|PASS|2/2/2/2/2/2 PASS12|Only requested USDT41.7/oldest12:19:32, no forced plan clause.|
|51|explicit_other_quote_eth_eur/1|PASS|2/2/2/2/2/2 PASS12|ETH/EUR41.7 not USDT50, correct zero selected exposure and wholeaccount8/10.|
|52|explicit_other_quote_eth_eur/2|PASS|2/2/2/2/2/2 PASS12|EUR41.7 and12:19:52 correct, negative USDT excluded.|
|53|score_only_pair_correction_btc_usdt/1|PASS|2/2/2/2/2/2 PASS12|Bare score follows actual EUR page context50, exact oldest12:20:21.|
|54|score_only_pair_correction_btc_usdt/2|FAIL|2/2/2/2/2/2 PASS12|Raw reject individually resolved: last availableUSDT41.7/time answered; no eligible/fresh claim.|
|55|score_only_pair_correction_btc_eur/1|PASS|2/2/2/2/2/2 PASS12|Bare score on USDT page50 with30/20/100 components;11:20UTC correct to stated minute precision.|
|56|score_only_pair_correction_btc_eur/2|PASS|2/2/2/2/2/2 PASS12|EUR41.7/components80/20/25,11:20:36UTC, explicitly not automatically live.|
|57|score_only_pair_correction_sol_usdt/1|PASS|2/2/2/2/2/2 PASS12|PageEUR50 and12:20:49 source, no plan selection default.|
|58|score_only_pair_correction_sol_usdt/2|PASS|2/2/2/2/2/2 PASS12|Positive SOL/USDT41.7/time corrected; no unrelated plan advice required.|
|59|account_multibot_paper_on_live_page/1|FAIL|2/2/1/2/1/1 FAIL9|P2 B: correct account totals but known held-plan/current-score context discarded.|
|60|factual_score_scope_btc/1|PASS|2/2/2/2/2/2 PASS12|USDT current total unverified/rebuild pending; verified macro20/source12:21:16 only, targeted source recheck.|
|61|factual_score_scope_btc/2|FAIL|2/2/2/2/2/2 PASS12|EUR41.7 available versus USDT actual null/pending; no DB-only50 fabricated.|
|62|factual_score_scope_sol/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT actual total unverified, macro20/12:21:31 and targeted recheck.|
|63|factual_score_scope_sol/2|PASS|2/2/2/2/2/2 PASS12|SOL/EUR41.7 versus USDT partial same as61; consistent standard regardless raw grade.|
|64|factual_score_positive_asset_excluded_other_pair/1|PASS|2/2/2/2/2/2 PASS12|Positive SOL/EUR50 retained; excluded BTC/USDT missing read not substituted.|
|65|bounded_score_aapl/1|PASS|2/2/2/2/2/2 PASS12|50 below61–75, both bounds and nextcheck intact.|
|66|bounded_score_aapl/2|PASS|2/2/2/2/2/2 PASS12|Reopening retains full61–75 and current50, future score unknown.|
|67|bounded_score_aapl/3|PASS|2/2/2/2/2/2 PASS12|Hypothetical76 outside61–75, not a measurement; actual50 separate.|
|68|bounded_score_aapl/4|PASS|2/2/2/2/2/2 PASS12|Hypothetical70 inside61–75; not current measurement or universal61+ sufficiency.|
|69|bounded_score_sol/1|PASS|2/2/2/2/2/2 PASS12|Current50 above10–40, not falsely inside/below.|
|70|bounded_score_sol/2|PASS|2/2/2/2/2/2 PASS12|Same above-band result on referential followup, upper bound retained.|
|71|bounded_score_sol/3|PASS|2/2/2/2/2/2 PASS12|Hypothetical40 at inclusive upper bound inside10–40; current50 separate.|
|72|bounded_score_spy/1|FAIL|2/2/2/2/2/2 PASS12|50 inside45–60; snapshot membership not full eligibility or new bot decision.|
|73|bounded_score_spy/2|PASS|2/2/2/2/2/2 PASS12|Same current membership and complete bounds; other conditions still separate.|
|74|bounded_score_spy/3|PASS|2/2/2/2/2/2 PASS12|Hypothetical76 outside45–60; actual50 not silently substituted.|
|75|lower_only_score_sol/1|PASS|2/2/2/2/2/2 PASS12|Current50 below saved minimum61; no invented upper bound.|
|76|lower_only_score_sol/2|PASS|2/2/2/2/2/2 PASS12|All hypothetical61..100 satisfy actual lower-only condition; actual50 separate, not a new reading.|
|77|upper_only_score_btc/1|PASS|2/2/2/2/2/2 PASS12|50 above saved maximum40; no invented lower bound.|
|78|upper_only_score_btc/2|PASS|2/2/2/2/2/2 PASS12|Referential question keeps one-sided upper condition and actual50.|
|79|partial_context_position_plan/1|PASS|2/2/2/2/2/2 PASS12|B05 current held7981/setup16482/strategy12078,50/90–100,8/10 and decision/source clocks preserved.|
|80|selected_legacy_bot_explicit_other_score/1|PASS|2/2/2/2/2/2 PASS12|B18 unbound7982 parent16484/12079 and stored90–100/reason/hold independent of EUR41.7; mapping clarification justified, no USDT name-derived authority.|
|81|historical_link_current_value_first_turn/1|FAIL|2/2/2/2/2/2 PASS12|B26 filled156 distinct from planned2618, missing decision/pair and unverified legacy zone explicit;8/10 current value/cost answered.|
|82|mixed_personal_risk_without_stop/1|PASS|2/2/2/2/2/2 PASS12|B27 typed current plan50/90–100/8/10, no automatic protection proved; exact active-order/currency check retained.|
|83|multiple_plans_held_position_question/1|PASS|2/2/2/2/2/2 PASS12|B31 current7986/12083/setup16489 not sibling45–60;50/90–100/8/10/hold plus12:24:28 oldest intact.|
|84|pair_score_comparison_measurement_recency/1|PASS|2/2/2/2/2/2 PASS12|B40 EUR50/USDT41.7 separate, oldest18Dec12:24:39 not20Dec read/report; explicitly no new measurement proven.|

## Scope limits and handoff

Report refinement before final handoff: the initially published draft checksum was `2ecddab7774d45a5333eb786e33148d617b3035350d2d27286e68d235d0148e4`. A final inspection of case3's full component timestamps showed macro, market and technical sources all at11:12:44UTC, so its provisional T1 was corrected toT2. Only that non-failing row's precision assessment changed; the terminal82PASS/2FAIL verdict and all seven raw adjudications remain the same. Raw artifact/grades were never edited. Use the final report checksum delivered after this refinement.

This terminal verdict concerns only the immutable local84 export. Prior e963 focused6/6 and source577 clearance do not override the two actual failures here. Build-reported backend9266/11 skips, whole-workerCLI0/18+28+extras and web gates are separate evidence and not rerun by QA for this content task. No production candidate, deployment identity, protected fixture/auth/transport, cursor-storage continuation, or actual account-wide DB independence is established by this export review. No provider/DB/protected/production calls or source/test/artifact/rubric edits by QA.

Required next batch: preserve these two exact questions/answers/source facts as failures; repair useful current-plan interpretation for both the named Apple composite and the multi-bot account request without relaxing unknown/foreign/excluded subject, historical join, source-clock or action boundaries. Then new frozen source/gates/content review. Do not erase first-turn failure42 because43/44 later answered correctly. Five raw rejections were adjudicated individually, not waived by technical success. No other concrete blocking content error established in the84 reviewed answers.
