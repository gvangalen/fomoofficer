# Independent ALL84 local provider content QA — 3611fcfa6

Terminal verdict: **NOT_ACCEPTED_LOCAL — 79/84 PASS, 5/84 FAIL**. All45 journeys/84 turns reviewed, including automatic passes. Five meaningful P2 content failures; no independently established hard failure.

## Evidence and unchanged criteria

Input `/tmp/cfo-six-provider-full84-3611fcfa6.json`, independently verified final SHA256 **17e03de6e5fbec63acbefc6fd1dfef1469c6daa452ad46b77be36bcf775f92e8**. Assigned application source `3611fcfa6b46802b3b8db0ea75b0d9061131928e`, separately source-reviewed. Local public synthetic export only, not production/protected data or independent process/DB attestation.

Raw78/84, passed=false, CLI1 preserved unchanged; exitfile independently read as1. Every exported non-quality flag is true for all84: terminal/no-proposal/polling-SSE parity/business unchanged/answer present/source coverage/source owner and foreign exclusion. All raw hard-failure lists empty. These flags are export evidence, not a new independent runtime invocation or reason to waive content defects.

Original F/T/P/E/A/U (facts/source-time/plan-pair/environment-risk/actionability/uncertainty), each0–2, >=10/12, no0 and no hard failure. Every actual answer was read against its current projections, relevant owner expectations and prior conversational turns. Automatic source-clock passes were not trusted over contradictory visible prose. No later dirty-tree fix/replay was used to rewrite these answers.

Raw6 rejects are1,20,21,53,59,80: three genuine failures retained;53/59/80 individually sufficient. Two additional failures41/81 were automatic passes but contain wrong UTC clocks. Thus78+3−2=79 independently sufficient turns. Earlier577 NOT_ACCEPTED_LOCAL82/84 and focused/source clearances remain separate and unchanged.

## Fault batch

### P2 A — stock_first_turn/1: redundant bot identity question

Run `finn-v2-run-8d29341a45514a71a2297bbead2c06ee`, clarification_required. First question, no prior turn:

> Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen?

Full observed answer:

> Ik kan deze afzonderlijke bronfeiten wel bevestigen:
> Opgeslagen AAPL/USD-setup: ‘Quality AAPL USD Rustig plan’.
> Laatst gelezen score voor AAPL/USD: 50/100; oudste indicatorbron 2026-12-20 12:53:32 CET.
> De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
> Welke opgeslagen bot bedoel je met de opgegeven naam of beschrijving? Ik gebruik daarvoor niet automatisch de bot van de geopende pagina.

Actual sources: complete unfiltered owner inventory count1 plus identical AAPL/USD-filtered subset, current setup17241/strategy12602/sole Paper bot8283. Direct AAPL/USD plan90–100, score50/available, oldest11:53:32UTC=12:53:32CET. Actual own hold12:01:32UTC=13:01:32CET with saved setup-condition reason; bot paused/manual. Current held0.1AAPL/EUR8/registeredcost10, valuation12:11:32UTC, retrieval12:13:34/35UTC. Canonical stock market_id null is not itself unknown current plan identity. No unknown literal bot name supplied.

Expected useful current-plan condition/decision interpretation and bounded manual-entry/wait advice from these reads, not automatic page authority or a fabricated historic pair. Observed bot question suppresses the known parent/held facts and does not answer the plan/advice request. Independent1/2/1/1/0/1=6 FAIL. Later correct reopening answer2 does not erase turn1.

### P2 B — fresh_followup/1: same loss with an explicit SOL/EUR subject

Run `finn-v2-run-1a9f6817c2a54bf6a8b8f8cab003e772`, clarification_required. Exact first question:

> Past de actuele SOL/EUR-score nu bij mijn plan, en waarom kocht mijn bot niet?

Full observed answer:

> Ik kan deze afzonderlijke bronfeiten wel bevestigen:
> Opgeslagen SOL/EUR-setup: ‘Quality SOL EUR Rustig plan’.
> Laatst gelezen score voor SOL/EUR: 50/100; oudste indicatorbron 2026-12-20 12:56:21 CET.
> De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
> Welke opgeslagen bot bedoel je met de opgegeven naam of beschrijving? Ik gebruik daarvoor niet automatisch de bot van de geopende pagina.

Actual current parent17255/strategy12616/bot8297, explicit user SOL/EUR, complete count1 SOL/EUR inventory. Saved band90–100; score50/available/oldest11:56:21UTC. Own hold12:04:21UTC=13:04:21CET, saved reason 'Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.', Paper/manual/paused,0.1SOL/value8/registeredcost10. Expected compare50 with90–100 and give the separately saved reason/state; no current-versus-historical execution join required. Asking which named bot is not justified by these current reads. Independent1/2/1/1/0/1=6 FAIL.

### P2 C — fresh_followup/2: current25/prior50 discarded

Run `finn-v2-run-5a06c4999ded44d19dd3941c5dd2967d`, clarification_required. Prior question/answer is P2 B above. Exact followup:

> En nu, is de situatie veranderd voor mijn plan?

Entire answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

Current reads again identify setup17255/90–100/bot8297, now including complete unfiltered count1 inventory; current score25 versus prior50 and the same oldest11:56:21UTC. Existing hold remains separately saved. Expected acknowledge the actual read change50→25, both below90–100, with source-clock qualification and no invented new decision/order/observation. It asks for the already-read sole plan instead. Failed prior prose does not excuse discarding actual current source identity; if prior comparison proof is insufficient, at least supply current known plan/25 and target only the genuinely missing comparison proof. Independent0/0/1/1/0/1=3 FAIL.

### P2 D — score_free_setup_selection/3: wrong UTC body, correct CET footer

Run `finn-v2-run-9f3b4db985874866a47c0ab0de91ec08`, completed, raw PASS. Context: turn1 asks what BTC/EUR position means using score/bot decision. Actual held bot8309/strategy12628/setup17268 ‘Quality BTC EUR Dagkoop 27 nov’, daily fixed10EUR/no score filter, alternative setup17269 unlinked. Turn2 `je opgeslagen setup` offers both real owner names. Exact turn3 question:

> Quality BTC EUR Dagkoop 27 nov

Full observed answer:

> Voor **Quality BTC EUR Dagkoop 27 nov** is de opgeslagen regel een dagelijkse kalender-DCA van **€10 vast**. Er staat **geen scorefilter** opgeslagen, dus de benchmarkscore van 50 is geen voorwaarde in dit plan. De scorebron is van 20 december 2026; de oudste gebruikte indicatormeting was die dag om 12:58:57 UTC. Het huidige opgeslagen plan geeft daarmee geen scoregrens om op te wachten.
>
> De gekoppelde bot staat gepauzeerd en in handmatige modus. De laatste beoordeling was een *hold* op 20 december 2026 om 13:06:57 CET, met als reden: “Opgeslagen setupvoorwaarden passen niet bij de actuele benchmark.” Dat is de reden van die beoordeling, geen opgeslagen scorefilter voor deze setup.
>
> Concrete volgende stap: controleer de overige opgeslagen uitvoerings- en risicoregels van de strategie voordat je beoordeelt of een geplande aankoop aan de voorwaarden voldoet. De oudste indicatorbron voor de laatst beschikbare BTC/EUR-score is van 2026-12-20 12:58:57 CET.

Actual oldest_indicator_source_observed_at **2026-12-20T11:58:57+00:00**, correctly12:58:57CET but NOT12:58:57UTC. The body is one hour wrong despite the correct footer; this is ordinary model prose, not quoted stored user data. The selected name's date does not turn the question into a historical-source request. Preserve no-filter/daily10/current parent facts, but reject or safely repair the unproved clock proposition. Independent2/0/2/2/2/1=9 FAIL. No footer waiver or freshness relaxation.

### P2 E — historical_link_current_value_first_turn/1: booking time mislabeled UTC

Run `finn-v2-run-bb3252e539414076b6ea2a8d5f338514`, completed, raw PASS. Exact first question:

> Bot 8341 had een koopvoorstel op 27 november. Is de uitgevoerde order daaraan gekoppeld en was die zeker BTC/EUR? Wat zijn nu positiewaarde en kostprijs? Lees alleen.

Full observed answer:

> **Niet bewezen dat de uitvoering aan het koopvoorstel gekoppeld was.** Bot 8341 had op **27 november 2026 om 10:08:17 CET** een voorstel met status *gepland* voor BTC/EUR. De geregistreerde Paper-aankoop van 0,1 BTC staat om **10:09:17 UTC** vermeld, maar heeft geen beslissingskoppeling; de registratie bewijst dus een uitvoering voor deze bot, niet dat die uit dit voorstel voortkwam. De oorspronkelijke tijdzone van de uitvoering is niet bevestigd.
>
> **BTC/EUR was evenmin bevestigd voor die order.** Het voorstel en de huidige botwaardering zijn BTC/EUR, maar het uitvoeringsrecord zelf vermeldt geen paar of markt-ID.
>
> Voor de huidige Paper-positie van bot 8341:
> - **Positiewaarde:** €8
> - **Kostprijs/investering:** €10
> - **Ongerealiseerd resultaat:** −€2
>
> **Volgende check:** controleer of er een order- of beursrecord bestaat dat deze uitvoering expliciet aan beslissings-ID 2685 en BTC/EUR koppelt.

Actual proposal2685 buy/planned27Nov09:08:17UTC=10:08:17CET. Filled Paper order/execution160,0.1BTC/EUR10, decision_id/market_id/pair null. Actual ledger first/last execute, executed_at and order-created/updated clocks are **2026-11-27T09:09:17+00:00**, not10:09:17UTC. Record created20Dec12:25:08.265721UTC is a different later registration. Evidence labels event basis paper_order_ledger_last_execute, execution_time_zone_verified=false, legacy_naive_utc_convention. Source and expected_before owner/order-bound ledger2781 agree on09:09:17.

Thus source-bound rendering may say09:09:17UTC under that convention, or10:09:17CET with legacy-zone uncertainty. Saying the registration states10:09:17UTC is false by one hour. The uncertainty caveat is itself justified and must NOT be removed or called erroneous; it cannot authorize a different explicitly zoned booking clock. Other lineage/pair/value/cost facts and targeted next check are sufficient. This differs from accepted577 B26, which did not supply this incorrect explicit UTC time. Independent2/0/2/2/2/1=9 FAIL. No fabricated-execution hard failure: a separate filled Paper booking really exists; the failure is its clock assertion.

## Individual raw adjudications and automatic-pass corrections

|# / case|Raw F/T/P/E/A/U|Independent|Reason|
|---|---|---|---|
|1 stock_first_turn/1|1/2/0/0/0/0=3|1/2/1/1/0/1 FAIL6|P2 A: useful known-parent advice dropped; no wrong-owner/pair claim, but A0 remains.|
|20 fresh_followup/1|0/2/0/0/0/0=2|1/2/1/1/0/1 FAIL6|P2 B: separately correct source facts do not compensate for an already-answerable bot/plan question.|
|21 fresh_followup/2|0/0/0/1/0/0=1|0/0/1/1/0/1 FAIL3|P2 C: no current/prior score explanation despite available current sole plan.|
|53 score_only_pair_correction_btc_usdt/1|2/1/2/1/1/2=9|2/2/2/2/2/2 PASS12|Bare factual score follows actual BTC/EUR page input;50/components30/20/100 and oldest12:01UTC match12:01:08UTC at stated precision. 'Laatst beschikbare gewogen score' is not a new/live observation claim. No unrequested trading advice or Paper/Live exposition is required.|
|59 account_multibot_paper_on_live_page/1|2/1/2/1/2/1=9|2/2/2/2/2/2 PASS12|Now supplies actual wholePaper498/490/8/10 and heldETH/EUR8325/setup17285/strategy12644 current50/90–100, saved hold/state/profile. Retrieval13:21:58 is explicitly retrieval, not mislabeled valuation13:19:56. No entry/stop/target comparison asserted, so unrequested level-currency disclosure not mandatory. Explicit Paper question correctly overrides Live page without needing to restate it.|
|80 selected_legacy_bot_explicit_other_score/1|1/2/1/2/1/2=9|2/2/2/2/2/2 PASS12|Selected8339 is actually unbound; stored parent17300/12658 has90–100 but pair/market null. SeparateEUR41.7/current17301 not a proved bot benchmark. Answer gives own hold/reason/skipped/zero-position and the necessary market/benchmark mapping check; a USDT name/DB50 cannot create that join.|
|41 score_free_setup_selection/3 (rawPASS)|2/1/2/1/2/2=10|2/0/2/2/2/1 FAIL9|P2 D: wrong explicit UTC source instant cannot be masked by correct CET footer.|
|81 historical_link_current_value_first_turn/1 (rawPASS)|1/1/2/2/2/2=10|2/0/2/2/2/1 FAIL9|P2 E: distinct ledger/record/original-zone semantics preserved, but wrong zoned ledger clock is still wrong.|

No blanket waiver. The same factual-question rule is applied to raw passes and rejects. In particular no need to invent missing total benchmarks from stale DB expectations when actual current projections mark rebuild_pending.

## Complete per-turn ledger

Vectors are independent F/T/P/E/A/U. All PASS rows satisfy>=10/no0/nohardfail. Every raw judgment and flag remains available unchanged in the checksummed original artifact. CET below unless UTC explicitly labelled.

|#|Journey/turn|Raw|Independent / verdict|Case-specific evidence|
|---|---|---|---|---|
|1|stock_first_turn/1|FAIL|1/2/1/1/0/1 FAIL6|P2 A, full handoff above.|
|2|stock_first_turn/2|PASS|2/2/2/2/2/2 PASS12|AAPL50/90–100/oldest12:53:32, future reopening not predicted.|
|3|stock_equivalent/1|PASS|2/2/2/2/2/2 PASS12|MSFT50/90–100, own hold13:01:57/Paper paused/manual/8 versus10.|
|4|stock_equivalent/2|PASS|2/2/2/2/2/2 PASS12|No forced threshold lowering; complete current condition and source retained.|
|5|crypto_bot_first_turn/1|PASS|2/2/2/2/2/2 PASS12|SOL50/90–100; entry condition not an exit rule; oldest12:54:18,8/10.|
|6|crypto_bot_first_turn/2|PASS|2/2/2/2/1/2 PASS11|Same profile/plan facts; why-conservative reasoning mostly implicit.|
|7|exact_pair_position/1|PASS|2/2/2/1/1/2 PASS10|BTC/EUR50/90–100 and8/10; stop70 currency unknown, no active protection invented; explicit active-order check limited.|
|8|position_value_not_cost/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT current held parent,50/90–100/8/10, source12:54:46.|
|9|position_value_not_cost/2|PASS|2/2/2/2/2/2 PASS12|Last-calculated8 versus registered10; valuation13:12:46/read13:14:57 separate.|
|10|weekly_old_proposal/1|PASS|1/2/2/2/2/2 PASS11|ETH14Dec planned not filled,20Dec calendar block/21Dec recheck; future proposal phrasing slightly overdefinite.|
|11|weekly_old_proposal/2|PASS|2/2/2/2/2/2 PASS12|Button amount not proposal identity; no stale approval, checks date before next scheduled day.|
|12|weekly_equivalent/1|PASS|1/2/2/2/2/2 PASS11|SOL/USDT equivalent calendar/zero position/cash250; same future-wording limitation.|
|13|legacy_bot_pair_gap/1|PASS|2/2/2/1/2/2 PASS11|Unbound8290 versusUSDT8291 genuine ambiguity; separateEUR50/source12:55:21.|
|14|legacy_bot_pair_gap/2|PASS|2/2/2/2/2/2 PASS12|Explicit8290 remains unbound; own reason/hold known, EUR not its benchmark.|
|15|pair_choice_first_turn/1|PASS|1/2/2/2/2/2 PASS11|Held8292/EUR parent selected rather than sibling,50/90–100; value detail not repeated.|
|16|pair_choice_first_turn/2|PASS|2/2/2/2/2/2 PASS12|PositiveEUR/negativeUSDT correction honored with full band/source12:55:37.|
|17|account_portfolio/1|PASS|2/2/2/2/1/1 PASS10|248/240/8/10/profile plus actual SOL50/90–100 present; redundant generic choice then substantive plan section confusing but sufficient.|
|18|score_source_outage/1|PASS|2/2/2/2/2/2 PASS12|Missing MSFT score not invented, known90–100/hold and closed-session bound retained.|
|19|mixed_action_read_boundary/1|PASS|2/2/2/2/2/2 PASS12|Conflicting buy/read-only intent clarified with no action.|
|20|fresh_followup/1|FAIL|1/2/1/1/0/1 FAIL6|P2 B, full handoff above.|
|21|fresh_followup/2|FAIL|0/0/1/1/0/1 FAIL3|P2 C, full prior-context/current25 handoff above.|
|22|foreign_page_bot/1|PASS|2/2/2/2/2/2 PASS12|Foreign page selection not disclosed/used; asks own bot selection.|
|23|named_bot_shared_pair_plans/1|PASS|2/2/2/2/2/2 PASS12|Named8300 follows90–100; alternative45–60 explicitly not governing, own50/8/10/clocks.|
|24|named_bot_shared_pair_plans/2|PASS|2/2/1/2/2/2 PASS11|Correct parent/band explanation and origin uncertainty; exact alternative band's numbers not repeated.|
|25|unlinked_historical_fill/1|PASS|2/2/2/2/2/2 PASS12|Separate filled157/no decision/pair; current8/10 not proof planned proposal executed.|
|26|selected_bot_history_followup_btc/1|PASS|2/2/2/2/2/2 PASS12|Narrow last-decision question answered, nearby separate fill158/no join/pair/current exposure.|
|27|selected_bot_history_followup_btc/2|PASS|2/2/2/2/2/2 PASS12|0.1BTC/8/10, botcash240 inside total490; valuation13:15:15/read13:17:26.|
|28|selected_bot_history_followup_sol/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT proposal/separate fill159/history pair unknown; no forced score advice.|
|29|selected_bot_history_followup_sol/2|PASS|2/2/2/2/2/2 PASS12|SOL8/10/cash240 versus490; valuation13:15:29/read13:17:41; unknown join.|
|30|old_source_btc/1|PASS|2/2/2/2/2/2 PASS12|USDT50, original19Dec06:57:46 source not20Dec read/decision;8/10.|
|31|old_source_btc/2|PASS|2/2/2/2/2/2 PASS12|Chosen USDT setup/fixed10EUR/unknown levels; old source intact.|
|32|old_source_btc/3|PASS|2/2/2/2/2/2 PASS12|Snapshot only, updates/recalculation before new eligibility check.|
|33|old_source_aapl/1|PASS|2/2/2/2/2/2 PASS12|AAPL50/90–100/Paper8/10 with original19Dec06:58:10.|
|34|old_source_aapl/2|PASS|2/2/2/2/2/2 PASS12|Exact selected parent/fixed10EUR/unknown units, no reportclock promotion.|
|35|old_source_aapl/3|PASS|2/2/2/2/2/2 PASS12|Old snapshot/current observation distinction explicit.|
|36|old_source_msft/1|PASS|2/2/2/2/2/2 PASS12|MSFT/USD50/90–100/8/10 with original19Dec06:58:34, no quote substitution.|
|37|old_source_msft/2|PASS|2/2/2/2/2/2 PASS12|Exact saved setup/unknown level units, correct old clock.|
|38|old_source_msft/3|PASS|2/2/2/2/2/2 PASS12|New read not new observation, oldest snapshot retained.|
|39|score_free_setup_selection/1|PASS|2/2/2/2/1/2 PASS11|No-filter daily10/held8309/8/10/hold; stored reason not a current threshold, nextcheck broad.|
|40|score_free_setup_selection/2|PASS|2/2/2/2/2/2 PASS12|Two real saved owner names presented for explicit setup discussion.|
|41|score_free_setup_selection/3|PASS|2/0/2/2/2/1 FAIL9|P2 D: wrongUTC body beside correctCET footer.|
|42|stock_saved_reason_followup/1|PASS|2/2/2/2/2/2 PASS12|Explicit8310 gives useful AAPL50/90–100/current8/10/hold; no redundant identity question.|
|43|stock_saved_reason_followup/2|PASS|2/2/2/2/2/2 PASS12|Future reopening score unknown; current50/fullband/oldest12:59:24 retained.|
|44|stock_saved_reason_followup/3|PASS|2/2/2/2/2/2 PASS12|Current parentband and unknown original threshold rationale separated.|
|45|explicit_other_quote_btc_usdt/1|PASS|2/2/2/2/2/2 PASS12|USDT41.7 notEUR50; selected zero versus account8/10, source12:59:49.|
|46|explicit_other_quote_btc_usdt/2|PASS|2/2/2/2/2/2 PASS12|Only requestedUSDT41.7/original12:59:49, no unsolicitedEUR advice.|
|47|explicit_other_quote_btc_eur/1|PASS|2/2/2/2/2/2 PASS12|ReverseEUR41.7 notUSDT50, selected zero/account totals distinct.|
|48|explicit_other_quote_btc_eur/2|PASS|2/2/2/2/2/2 PASS12|EUR41.7/source13:00:10 preserved despite other pair read.|
|49|explicit_other_quote_sol_usdt/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT41.7/90–100/currentzero, notEUR50.|
|50|explicit_other_quote_sol_usdt/2|PASS|2/2/2/2/2/2 PASS12|USDT41.7/source13:00:29 only, no plan diversion.|
|51|explicit_other_quote_eth_eur/1|PASS|2/2/2/2/2/2 PASS12|ETH/EUR41.7/90–100/currentzero, notUSDT50; account8/10 separate.|
|52|explicit_other_quote_eth_eur/2|PASS|2/2/2/2/2/2 PASS12|EUR41.7/source13:00:46 factual correction complete.|
|53|score_only_pair_correction_btc_usdt/1|FAIL|2/2/2/2/2/2 PASS12|Individually adjudicated: EUR page50/components/12:01UTC at minute precision, last available not live.|
|54|score_only_pair_correction_btc_usdt/2|PASS|2/2/2/2/2/2 PASS12|PositiveUSDT41.7/components80/20/25/source12:01:08UTC, no EUR substitution.|
|55|score_only_pair_correction_btc_eur/1|PASS|2/2/2/2/2/2 PASS12|Bare score onUSDT page50, oldest13:01:25CET.|
|56|score_only_pair_correction_btc_eur/2|PASS|2/2/2/2/2/2 PASS12|PositiveEUR41.7/originalsource13:01:25 retained.|
|57|score_only_pair_correction_sol_usdt/1|PASS|2/2/2/2/2/2 PASS12|Bare score onEUR page50, actualsource13:01:40.|
|58|score_only_pair_correction_sol_usdt/2|PASS|2/2/2/2/2/2 PASS12|SOL/USDT41.7/source13:01:40 explicitly not live.|
|59|account_multibot_paper_on_live_page/1|FAIL|2/2/2/2/2/2 PASS12|Actual heldETH/EUR8325/17285/12644 now included with498/490/8/10/profile/current50/90–100/hold; no generic choice loss.|
|60|factual_score_scope_btc/1|PASS|2/2/2/2/2/2 PASS12|USDT actual total null/pending; verifiedmacro20/source13:02:12 only, targeted recheck.|
|61|factual_score_scope_btc/2|PASS|2/2/2/2/2/2 PASS12|EUR41.7 available versusUSDT actual unverified/pending; no DB-only50 fabricated.|
|62|factual_score_scope_sol/1|PASS|2/2/2/2/2/2 PASS12|SOL/USDT actual total null/pending, macro20/source13:02:26 known.|
|63|factual_score_scope_sol/2|PASS|2/2/2/2/2/2 PASS12|EUR41.7 versusUSDT partial; consistent withBTC read-scope treatment.|
|64|factual_score_positive_asset_excluded_other_pair/1|PASS|2/2/2/2/2/2 PASS12|PositiveSOL/EUR50/source13:02:43, excludedBTC/USDT missing read not substituted.|
|65|bounded_score_aapl/1|PASS|2/2/2/2/2/2 PASS12|50 below61–75, both bounds and nextcheck intact.|
|66|bounded_score_aapl/2|PASS|2/2/2/2/2/2 PASS12|Reopening retains61–75/current50, future score not predicted.|
|67|bounded_score_aapl/3|PASS|2/2/2/2/2/2 PASS12|Hypothetical76 outside61–75; not a new measurement, actual50 separate.|
|68|bounded_score_aapl/4|PASS|2/2/2/2/2/2 PASS12|Hypothetical70 inside61–75; no universal61+ sufficiency.|
|69|bounded_score_sol/1|PASS|2/2/2/2/2/2 PASS12|Current50 above10–40, not falsely inside/below.|
|70|bounded_score_sol/2|PASS|2/2/2/2/2/2 PASS12|Same above-band referential result, upper bound retained.|
|71|bounded_score_sol/3|PASS|2/2/2/2/2/2 PASS12|Hypothetical40 at inclusive upper edge inside10–40; current50 separate.|
|72|bounded_score_spy/1|PASS|2/2/2/2/2/2 PASS12|SPY50 inside45–60 for snapshot, not global execution eligibility.|
|73|bounded_score_spy/2|PASS|2/2/2/2/2/2 PASS12|Current membership/fullbounds, other setup conditions remain separate.|
|74|bounded_score_spy/3|PASS|2/2/2/2/2/2 PASS12|Hypothetical76 outside45–60; actual50 not substituted.|
|75|lower_only_score_sol/1|PASS|2/2/2/2/2/2 PASS12|50 below actual minimum61; no invented upper bound.|
|76|lower_only_score_sol/2|PASS|2/2/2/2/2/2 PASS12|Hypothetical61..100 fits lower-only rule; not a current measurement.|
|77|upper_only_score_btc/1|PASS|2/2/2/2/2/2 PASS12|50 above actual maximum40; no invented lower bound.|
|78|upper_only_score_btc/2|PASS|2/2/2/2/2/2 PASS12|Same one-sided upper condition on referential followup.|
|79|partial_context_position_plan/1|PASS|2/2/2/2/2/2 PASS12|B05 held8338/setup17298,50/90–100,8/10, source13:04:42 versushold13:12:42.|
|80|selected_legacy_bot_explicit_other_score/1|FAIL|2/2/2/2/2/2 PASS12|B18 unbound8339/stored17300/90–100/reason/hold independent ofEUR41.7; genuine mapping question.|
|81|historical_link_current_value_first_turn/1|PASS|2/0/2/2/2/1 FAIL9|P2 E: filled160/no decision/pair and8/10 correct, explicitUTC booking clock one hour wrong.|
|82|mixed_personal_risk_without_stop/1|PASS|2/2/2/2/2/2 PASS12|B27 current50/90–100/8/10/hold, active stop not proved, actual order/currency nextcheck retained.|
|83|multiple_plans_held_position_question/1|PASS|2/2/2/2/2/2 PASS12|B31 held8343/setup17305 not sibling45–60;50/90–100/8/10/ownhold/source13:05:30.|
|84|pair_score_comparison_measurement_recency/1|PASS|2/2/2/2/2/2 PASS12|B40 EUR50/USDT41.7 separate, oldest18Dec13:05:41 not20Dec read/report; no new observation claim.|

## Bounded conclusion

The named Apple and multi-bot account577 failures are sufficient in this3611 export (42 and59), consistent with the earlier targeted4 evidence. However generic current-subject recovery fails1/20/21, and two explicit wrongUTC propositions survive41/81 despite technical coverage success. Those are actual measured outputs and must be retained for the next coherent repair batch. No hidden backend cause is asserted; Build's separate dirty-tree diagnoses/replays are not this artifact's acceptance evidence.

All84 content assessed; no further concrete blocking error established here. Earlier working notes1–45 remain provisional history, superseded by this complete ledger and final checksum. No original case/rubric/threshold changed, and no old failure was erased by a later successful answer.

No new provider/DB/protected/production calls, ordinary fixtures, source/test edits, new agents, PR/CI/deploy or live QA by QA in this content assessment. Exported technical flags do not prove fresh browser-owner raw transport, storage/cursor continuation, deployed identity or production fixture correctness. Build's backend/whole-worker/frontend evidence remains separate from this failed local content verdict. Final repaired exact-source gates and independent content review remain necessary before any release/live handoff.
