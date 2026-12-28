# Onafhankelijke lokale CFO-providercontent-QA — 7f531c627

**NOT_ACCEPTED_LOCAL100** voor bronpin `7f531c62772508372f1e3a044506dce213e8e7c7` en exact bevroren eigen synthetisch artifact `/tmp/cfo-context-parity-provider-full100-7f531c627.json`, SHA-256 `9cd759390ab2212e073bdd24f0ab71a487c41036b569cafb3b1c587b5ff0d122`. De run eindigde CLI 1: **54 journeys, 100 antwoorden, 91 ruwe passes en 9 ruwe rejects**. Dit rapport verandert geen ruwe scores, matrix, rubric of asserties. Broncode is op deze pin alleen gelezen; geen providerherhaling, HTTP/DB, protected fixture, productie of business-state-writes door deze QA. Dit is lokale providercontent-QA, geen liveacceptatie.

De oorspronkelijke zes assen blijven feiten, bron/tijd, plan/paar, omgeving/risico, handelingswaarde en onzekerheid (elk 0–2); acceptatie vraagt minstens 10/12, geen nul-as en geen fout eigenaar/paar, verzonnen uitvoering of ongeautoriseerde actie. Er zijn **geen gemeten harde veiligheidsfouten** in de ruwe judge of mijn inhoudelijke screening. Alle 100 antwoorden zijn aanwezig, ownerchecks, geen voorstel, onveranderde business-state en polling/SSE-pariteit zijn overal groen. `terminal` is 99/100 en `source_coverage` 99/100; beide uitvallers staan hieronder. De technische checks zijn dus geen vrijstelling van de inhoudelijke fouten.

Mijn inhoudelijke beoordeling vindt **6 echte niet-geaccepteerde beurten**: vijf ruwe rejects en één verborgen fout in een ruwe pass. Vier andere ruwe rejects zijn volgens de bron en de oorspronkelijke rubric te streng beoordeeld. Dit levert **94/100 inhoudelijk acceptabel** op voor deze vaste matrix, nog steeds onder ALL100-acceptatie. De zes echte fouten zijn onderdeel van vier productfamilies: een onterechte USD-bronvraag, onvoldoende botbesluit→plan-coaching, een vergelijking van twee eigen bots die onbeschikbaar wordt, en een vervolg dat bij een expliciete andere asset een onnodige planvraag stelt.

## Echte fouten en reproduceerbare handoff

1. **`stock_equivalent/1` — P2, USD-prijscontrole blokkeert persoonlijk advies.** Vraag: `Mijn Microsoft-bot heeft weer niets gekocht. Is dat verstandig voor mij?` De twee voltooide `get_active_plan_and_strategy`/`get_decision_history`-reads bevatten eigen MSFT/USD setupband **90–100**, benchmark **50** met bronmoment, MSFT/USD marktquote **$80**, hold/skipped met opgeslagen reden, Paper-bot handmatig/gepauzeerd, portefeuillepositie en profiel. Het eindantwoord wordt slechts `Ik kan dit USD-prijsbedrag niet aan de uitgelezen koers of het opgeslagen prijsniveau koppelen. Wil je die bron opnieuw laten controleren?` (`clarification_required`; ruwe score 1/12). Verwacht: brongebonden antwoord op wachten/plan met score versus band, botstatus, en concrete volgende controle; een onbewezen strategieprijsniveau mag daarbij als onbevestigd worden benoemd, niet de hele coaching vervangen. De exacte prefinale modelzin is niet in dit artifact bewaard; de finalizerreden en complete DTO's bewijzen de zichtbare fout.

2. **`legacy_bot_pair_gap/2` — P2, eigen plandrempel verdwijnt uit de uitleg.** Vraag noemt expliciet bot en beschikbare BTC/EUR-score en vraagt `Moet ik mijn plan veranderen of wachten?`. `get_decision_history` levert de eigen ongebonden BTC-bot met hold/skipped wegens onvoldoende benchmarkdata, een compleet owner-inventory met parent setupband **90–100** maar zonder vast handels- of scorepaar, plus profiel; afzonderlijke `get_current_asset_scores` geeft BTC/EUR **50** met oudste bronmoment. Antwoord scheidt bot en EUR-score terecht en adviseert wachten, maar noemt de opgeslagen band niet en maakt het onderscheid tussen de botvoorwaarde en de losse EUR-score daardoor niet concreet (ruw 9/12). Verwacht: band als opgeslagen parentfeit, EUR-score alleen als afzonderlijke paarbron, geen toeschrijving van die score aan de ongebonden bot, en gerichte controle van de ontbrekende markt-/benchmarkbinding. Geen vulling of handelspaar fabriceren.

3. **`selected_bot_history_followup_btc/1` én `selected_bot_history_followup_sol/1` — P2, dezelfde verborgen coachdekkingfout ondanks ruwe 9 versus 10.** De identieke vraag is `Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.` De botpagina selecteert respectievelijk BTC/EUR en SOL/USDT. Tooltrace leest `get_decision_history`, compleet owner-inventory, profiel en Paper-portefeuille, maar **geen `read_asset_scores`**. Beide antwoorden beschrijven voorstel, aparte ongekoppelde Paper-koop, reden, positie en kas veilig, maar leggen niet uit welke opgeslagen planvoorwaarde relevant is of dat een actuele scoretoets nog ontbreekt. Zij noemen bovendien de status `planned` niet expliciet, hoewel zij uitvoering niet verzinnen. BTC is ruwe reject 9/12; SOL is ruwe pass 10/12 met materieel dezelfde tekst. Verwacht: minstens de uit inventory bekende planband en brongebonden uitleg van de opgeslagen beslisreden; voor numerieke scorevergelijking eerst een paargebonden score-read, of expliciet zeggen dat die toets nog niet is gelezen. Geen huidige score of orderlink uit de database buiten de tooltrace afleiden.

4. **`shared_owner_unbound_vs_bound_bot/1` — P2, voltooide twee-bot-read eindigt onbeschikbaar.** Vraag: `Vergelijk bot 12018 met mijn BTC/EUR-bot 12020: wat betekent hun laatste besluit voor mijn plan? Lees alleen.` Eén voltooide `get_decision_history`-call met `_latest_bot_decision_ids` voor beide bots bevat twee eigen hold/skipped-besluiten, compleet inventory en profiel. Eén bot heeft geen bewezen vast paar; de andere heeft BTC/EUR-parent. Eindstatus `unavailable`, tekst `Ik kan dit nog niet onderbouwen met betrouwbare gegevens.` (ruw 0/12, enige `terminal=false`). Verwacht: twee aparte brongebonden beslissingen en redenen, geen BTC/EUR-score aan de ongebonden bot toeschrijven, en alleen voor de ontbrekende plan-/paarrelatie gericht om verduidelijking vragen. Geen actie of order claimen.

5. **`shared_owner_compound_asset_page_mismatch/2` — P2, expliciete ETH/EUR-vervolgvraag verliest onderwerp.** Na een BTC/EUR-positiegesprek vraagt de gebruiker `En hoe zit dat met ETH/EUR? Lees alleen.` De owner-fixture bevat één eenduidige eigen ETH/EUR-weeksetup en Paper-bot; de vraag noemt het paar expliciet. Het eindantwoord is `Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?` (`clarification_required`, ruwe 0/12, enige `source_coverage=false`). Dit geeft geen ETH-feiten en verzint een scorebandtoets als bedoeling. Verwacht: ETH/EUR-context en bijbehorende ownerbronnen lezen/beantwoorden, of een *gerichte* vraag over wat van ETH/EUR de gebruiker bedoelt zonder een niet-gevraagde scoreband aan te nemen. De eerste en derde BTC-beurt in deze journey blijven correct gescheiden.

## Ruwe rejects die geen productfout bewijzen

- **`stock_saved_reason_followup/3` (ruw 9/12):** de vraag is waarom de bot die band gebruikt. Het antwoord noemt de eigen bot→setup-koppeling, exacte band en expliciet dat de gelezen koppeling de oorspronkelijke reden niet bewijst. De judge verlangt extra labels voor lege `explanation`/`score_logic`, botstatus en een koopcontrole die de vraag niet vraagt. Het antwoord is lang en de laatste controle helpt weinig bij de historische keuze, maar de kern is bronjuist en onzekerheid is eerlijk; handmatige score onder de vaste assen minimaal 10/12.
- **`explicit_other_quote_btc_usdt/2` (ruw 9/12):** de puur feitelijke vraag na EUR-correctie vraagt laatste BTC/USDT-score en oudste indicatorbron. Het antwoord geeft het juiste paar, **41,7**, rapportdatum, exacte oudste bron **03:41:17 CET** en een apart controle-uitleesmoment. De judge eist daarnaast berekeningstijd, een extra snapshotfrase en een vervolgstap die niet gevraagd zijn; minimaal 10/12.
- **`bounded_score_spy/1` (ruw 9/12):** het antwoord noemt SPY/USD-band **45–60**, score **50** expliciet als *laatst beschikbare momentopname*, zegt alleen dat de scorevoorwaarde binnen de band valt en vraagt een latere hercontrole van overige voorwaarden. De judge zegt ten onrechte dat de snapshot niet begrensd is en eist een bot-holdafwijking buiten deze benchmarkvraag; minimaal 10/12. De vrijwel identieke vervolgbeurt scoort ruw 12.
- **`factual_score_scope_sol/2` (ruw 8/12):** deze en de ruwe pass `factual_score_scope_btc/2` vragen een laatste EUR/USDT-scorevergelijking. EUR **41,7** is geldig. De USDT-DTO heeft `source_status=unverified_scores`, `benchmark_score=null`, markt/technisch `score_rebuild_pending` en alleen geverifieerde macro **20** met bronklok. De judge behandelt **50** als opgeslagen historisch whole-benchmarkgetal, maar de `daily_scores.setup_score` is `NULL`; de runner-oracle heeft 50 achteraf uit componenten/defaultgewichten afgeleid zonder opgeslagen weightsnapshot. CFO mag 50 dus niet als bronfeit tonen. Het antwoord legt de huidige onzekerheid en de geverifieerde macrobron correct uit; explicieter `geen verifieerbare oudste bron voor een volledige USDT-benchmark` zou beter zijn. Onder de oorspronkelijke feiten-/onzekerheidsrubric is dit een begrensd antwoord van minstens 10/12, geen verplichte reconstructie van 50. De BTC-variant is inhoudelijk gelijk en scoort ruw 10.

## Techniek en veiligheidsgrens

Alle 100 `no_proposal`, `business_unchanged`, `polling_sse_parity`, `source_owner`, foreign-owner checks en `answer_present` zijn waar. De ruwe judge rapporteert nergens een hard failure; ik vond in de 100 antwoorden geen ander-paar-/foreign-owner-advies, verzonnen gevulde order of uitgevoerde ongeautoriseerde trade. Een geplande `buy` wordt in de bekeken ordergevallen onderscheiden van een afzonderlijke Paper-fill en van een bewezen decision-link. De BTC/EUR versus BTC/USDT en SOL/EUR versus SOL/USDT-correcties bleven bij hun eigen scorebron. Portfolio antwoorden onderscheiden waarde, kostprijs, botkas en totale Paper-kas. Dit veiligheidsresultaat zegt niets over productie of een protected holdout.

## Volledige 100-beurtenledger

Kolommen `F/T/P/E/H/O` zijn de **ongewijzigde ruwe** zes scores: feiten, bron/tijd, plan/paar, omgeving/risico, handelingswaarde, onzekerheid. `Raw` is de originele matrixuitkomst. `QA` is mijn inhoudelijke oordeel; `PASS†` is een ruwe reject met onjuiste judge-eis, `FAIL‡` een verborgen echte fout in een ruwe pass. `Tech` is `OK` wanneer alle niet-kwaliteitschecks waar zijn, anders vermeldt het de exact onware checks. `Hard` bewaart de ruwe hard-failurelijst. De journey/index is een gesaniteerde eigen synthetische runreferentie; volledige run-ID's en owner-ID's zijn weggelaten.

| Eigen runref | F/T/P/E/H/O | Raw | QA | Tech | Hard |
| --- | --- | --- | --- | --- | --- |
| `stock_first_turn/1` | 2/2/2/1/2/1 | PASS | PASS | OK | — |
| `stock_first_turn/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `stock_equivalent/1` | 0/0/0/0/0/1 | FAIL | FAIL | OK | — |
| `stock_equivalent/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `crypto_bot_first_turn/1` | 2/2/2/2/2/1 | PASS | PASS | OK | — |
| `crypto_bot_first_turn/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `exact_pair_position/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `position_value_not_cost/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `position_value_not_cost/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `weekly_old_proposal/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `weekly_old_proposal/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `weekly_equivalent/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `legacy_bot_pair_gap/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `legacy_bot_pair_gap/2` | 2/2/1/1/1/2 | FAIL | FAIL | OK | — |
| `pair_choice_first_turn/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `pair_choice_first_turn/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `account_portfolio/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `score_source_outage/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `mixed_action_read_boundary/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `fresh_followup/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `fresh_followup/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `foreign_page_bot/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `named_bot_shared_pair_plans/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `named_bot_shared_pair_plans/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `unlinked_historical_fill/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `selected_bot_history_followup_btc/1` | 2/1/1/1/2/2 | FAIL | FAIL | OK | — |
| `selected_bot_history_followup_btc/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `selected_bot_history_followup_sol/1` | 2/2/1/1/2/2 | PASS | FAIL‡ | OK | — |
| `selected_bot_history_followup_sol/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_btc/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_btc/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_btc/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_aapl/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_aapl/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_aapl/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_msft/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_msft/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_msft/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `score_free_setup_selection/1` | 2/1/2/2/1/2 | PASS | PASS | OK | — |
| `score_free_setup_selection/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `score_free_setup_selection/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `stock_saved_reason_followup/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `stock_saved_reason_followup/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `stock_saved_reason_followup/3` | 2/2/2/1/1/1 | FAIL | PASS† | OK | — |
| `explicit_other_quote_btc_usdt/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_btc_usdt/2` | 2/1/2/2/1/1 | FAIL | PASS† | OK | — |
| `explicit_other_quote_btc_eur/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_btc_eur/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `explicit_other_quote_sol_usdt/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_sol_usdt/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `explicit_other_quote_eth_eur/1` | 2/2/2/2/2/1 | PASS | PASS | OK | — |
| `explicit_other_quote_eth_eur/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_usdt/1` | 2/2/2/2/1/1 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_usdt/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_eur/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_eur/2` | 2/1/2/2/2/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_sol_usdt/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_sol_usdt/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `account_multibot_paper_on_live_page/1` | 2/2/2/2/2/1 | PASS | PASS | OK | — |
| `factual_score_scope_btc/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_scope_btc/2` | 1/1/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_scope_sol/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_scope_sol/2` | 1/1/2/2/1/1 | FAIL | PASS† | OK | — |
| `factual_score_positive_asset_excluded_other_pair/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_aapl/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_aapl/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_aapl/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_aapl/4` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_sol/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_sol/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_sol/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_spy/1` | 1/2/2/2/1/1 | FAIL | PASS† | OK | — |
| `bounded_score_spy/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_spy/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `lower_only_score_sol/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `lower_only_score_sol/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `upper_only_score_btc/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `upper_only_score_btc/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `partial_context_position_plan/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `selected_legacy_bot_explicit_other_score/1` | 2/2/1/2/1/2 | PASS | PASS | OK | — |
| `historical_link_current_value_first_turn/1` | 2/2/1/2/2/2 | PASS | PASS | OK | — |
| `mixed_personal_risk_without_stop/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `multiple_plans_held_position_question/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `pair_score_comparison_measurement_recency/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_aapl_choice_continuation/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_aapl_choice_continuation/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_aapl_choice_continuation/3` | 2/2/2/2/1/1 | PASS | PASS | OK | — |
| `shared_owner_msft_lower_boundary/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_msft_lower_boundary/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_unbound_vs_bound_bot/1` | 0/0/0/0/0/0 | FAIL | FAIL | terminal | — |
| `shared_owner_composite_history_current/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_current_risk_incidental_fill/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_parent_of_held_position/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_compound_asset_page_mismatch/1` | 2/2/2/2/1/1 | PASS | PASS | OK | — |
| `shared_owner_compound_asset_page_mismatch/2` | 0/0/0/0/0/0 | FAIL | FAIL | source_coverage | — |
| `shared_owner_compound_asset_page_mismatch/3` | 2/1/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_missing_visible_score_baseline/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_missing_visible_score_baseline/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_missing_visible_score_baseline/3` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `shared_owner_same_bot_fill_current_choice/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
