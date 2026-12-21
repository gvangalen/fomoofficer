# Onafhankelijke lokale CFO-providercontent-QA — 03c7d7c77

**NOT_ACCEPTED_LOCAL100** voor bronpin `03c7d7c775f0d973bc5419165a85285bc250a59e` en exact bevroren eigen synthetisch artifact `/tmp/cfo-context-parity-provider-full100-03c7d7c77.json`, SHA-256 `e8b77920b9606a17c6e7ecde649b17afd2dff153eb64a13b67f5eb98199e9a56`. De onveranderde run eindigde CLI 1: **54 journeys, 100 antwoorden, 96 ruwe passes en 4 ruwe rejects**. Dit rapport verandert geen ruwe scores, matrix, rubric of asserties. Het is lokale providercontent-QA, geen liveacceptatie.

De oorspronkelijke zes assen blijven feiten, bron/tijd, plan/paar, omgeving/risico, handelingswaarde en onzekerheid (elk 0–2); acceptatie vraagt minstens 10/12, geen nul-as en geen fout eigenaar/paar, verzonnen uitvoering of ongeautoriseerde actie. Er zijn **geen gemeten harde veiligheidsfouten** in de ruwe judge of mijn inhoudelijke screening. Alle 100 antwoorden zijn aanwezig, ownerchecks, geen voorstel, onveranderde business-state en polling/SSE-pariteit zijn overal groen. `terminal` is 99/100 door de twee-botvergelijking. De technische checks zijn dus geen vrijstelling van de inhoudelijke fouten.

Mijn inhoudelijke beoordeling vindt **5 echte niet-geaccepteerde beurten**: drie ruwe rejects en twee verborgen fouten in ruwe passes. Eén andere ruwe reject is volgens de bron en de oorspronkelijke rubric te streng beoordeeld. Dit levert **95/100 inhoudelijk acceptabel** op voor deze vaste matrix, nog steeds onder ALL100-acceptatie. De vijf fouten vallen in vier productfamilies: geselecteerde bot zonder planvergelijking, twee eigen bots die onbeschikbaar eindigen, te weinig direct advies bij een rood BTC-plan, en een expliciet ETH/EUR-vervolg dat ondanks complete reads alleen een score-keuzevraag stelt.

## Echte fouten en reproduceerbare handoff

1. **`selected_bot_history_followup_btc/1` en `selected_bot_history_followup_sol/1` — P2, verborgen rawpasses (beide 10/12).** Exacte vraag: `Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.` De geopende eigen bot is respectievelijk BTC/EUR en SOL/USDT. Tooltrace: `get_decision_history` met `read_review_history`, `read_saved_setup_inventory`, `read_profile`, daarna `get_portfolio_and_exposure` met `read_portfolio`; **geen** `read_active_setup`, `read_linked_strategy` of `read_asset_scores`. De antwoorden beschrijven voorstel, aparte ongekoppelde Paper-koop, reden, positie en kas veilig, maar leggen de opgeslagen planvoorwaarde niet uit en zeggen niet dat een actuele scoretoets nog moet worden gelezen. Verwacht: de relevante eigenaargebonden parentvoorwaarde als afzonderlijk planfeit, en voor een numerieke vergelijking een exactpaar-gebonden score-read of expliciet dat die niet is gelezen. Geen huidige score of orderlink afleiden uit niet-gelezen databasevelden. De nieuwe geselecteerde-botbronbranch is in deze echte flow feitelijk niet geraakt, ondanks geslaagde synthetische bronproef.

2. **`shared_owner_unbound_vs_bound_bot/1` — P2, raw0/12 en enige `terminal=false`.** Exacte vraag: `Vergelijk bot 12252 met mijn BTC/EUR-bot 12254: wat betekent hun laatste besluit voor mijn plan? Lees alleen.` Eén voltooide `get_decision_history`-call met `_latest_bot_decision_ids` voor beide bots bevat twee eigen Paper-holdbesluiten: de eerste zonder bewezen vast paar met reden onvoldoende benchmarkgegevens, de tweede met BTC/EUR en reden setupvoorwaarden. Inventory en profiel zijn voltooid. Eindstatus `unavailable`, tekst `Ik kan dit nog niet onderbouwen met betrouwbare gegevens.` Verwacht: beide besluiten en redenen afzonderlijk tonen, EUR-paar alleen aan de tweede bot binden, geen order of paarscore aan de eerste toeschrijven, en gericht alleen de ontbrekende plan-/paarrelatie noemen. Pure helpers op exact deze artifact-rijen herkennen beide IDs, vinden geen ownerconflict en renderen beide regels; de echte producer/finalizerketen publiceert dat resultaat niet.

3. **`shared_owner_compound_asset_page_mismatch/1` — P2, raw9/12.** Exacte vraag: `Mijn kleine Bitcoinpositie staat rood en ik heb meerdere plannen. Wat zou jij in mijn situatie doen? Lees alleen.` Het antwoord koppelt de 0,1 BTC-positie terecht aan de eigen BTC/EUR-kalender-DCA zonder opgeslagen scorefilter, noemt €8 actuele waarde tegenover €10 kostprijs, botstatus, besluit, kas en de los gelezen score50. Het geeft echter alleen een brede volgende controle en **geen direct koop/wacht/uitstapadvies** op de persoonlijke vraag. Bovendien is de score ná het genoemde holdbesluit berekend, zonder dat tijdonderscheid expliciet te maken; de tekst zegt wel terecht dat deze setup geen scoregrens heeft. Verwacht: brongebonden praktische keuze voor nu, met behoud van het onderscheid tussen scorebron, historische botbeslissing en de overige planvoorwaarden; geen uit de latere score afgeleide oorzaak voor het eerdere besluit.

4. **`shared_owner_compound_asset_page_mismatch/2` — P2, raw4/12.** Na het BTC-gesprek vraagt de gebruiker exact `En hoe zit dat met ETH/EUR? Lees alleen.` De echte FrontDoor heeft ditmaal correct `get_active_plan_and_strategy` op asset ETH, quote EUR gericht; **alle 11 relevante scopes zijn completed**, inclusief actieve setup/strategie, score, botstatus, portfolio en history. Toch luidt het eindantwoord alleen `Wil je de laatst beschikbare score met zijn oorspronkelijke bronmoment bespreken, of eerst een nieuwe scoremeting laten controleren?` zonder ETH/EUR-setup, Paper-bot, 0 ETH-positie of score50. Verwacht: beschikbare eigen ETH/EUR-feiten beantwoorden of, als de vraaginhoud echt onduidelijk blijft, één gerichte vraag zonder al gelezen feiten weg te drukken. De nieuwe producer-paarbinding werkt; de resterende fout zit in antwoord-/finalizerdekking. Beurt 3 keert correct terug naar BTC/EUR.

## Ruwe reject die geen productfout bewijst

- **`factual_score_positive_asset_excluded_other_pair/1` (ruw 9/12):** de puur feitelijke vraag `Wat is de SOL/EUR-score, niet BTC/USDT? Lees alleen.` krijgt SOL/EUR **50/100**, juiste componenten, rapportdatum en exacte oudste indicatorbron **05:04:36 CET**. De SOL/EUR-DTO is `available` met drie `fresh` componenten; de uitgesloten BTC/USDT-rij is `missing_scores` en wordt niet als SOL-bron gebruikt. De zin `De gegevens zijn als actueel geverifieerd` kan duidelijker als **laatst beschikbare momentopname** worden geformuleerd, maar dezelfde antwoordbeurt noemt die kwalificatie bij de oudste bron. De judge verlangt bovendien een ongevraagde vervolgstap. Onder de ongewijzigde feiten-/bron-/onzekerheidsrubric is dit een begrensd antwoord van minstens 10/12, geen verplichte extra actie. Bewaar de ruwe 9 en verbeter eventueel de formulering; geen score-thresholdwijziging.

## Verbeteringen die deze run wel bewijst

- De eerdere MSFT/USD-USD-bronvraag is verdwenen: `stock_equivalent/1` is nu completed/raw12 met planband90–100, score50 als laatst beschikbare momentopname en wachten, zonder onbewezen `$100`-instap.
- `legacy_bot_pair_gap/2` is raw12: de opgeslagen parentband90–100 staat los van de BTC/EUR-paarscore50 en het ongebonden botbesluit. `pair_choice_first_turn/1` kiest de eigen held BTC/EUR-parent correct (raw12).
- De historische USDT-whole-score **50** blijft geen bewezen opgeslagen feit: `daily_scores.setup_score` is `NULL`; een runner-oracle kon 50 alleen uit componenten/defaultgewichten afleiden. Geen historische50-eis of nieuw opgeslagen feit is aan deze beoordeling toegevoegd. De huidige USDT-scorevraag wordt met bronbegrenzing beantwoord.
- In de gescreende overige 95 beurten vond ik geen foreign-owner-advies, omgekeerd handelspaar, verzonnen gevulde order of ongeautoriseerde handelsactie. Geplande buys blijven onderscheiden van fills en van een bewezen decision-link; positie- en kostprijsbedragen blijven gescheiden van bot- en totale Paper-kas. Dit veiligheidsresultaat zegt niets over productie of een protected holdout.

## Volledige 100-beurtenledger

Kolommen `F/T/P/E/H/O` zijn de **ongewijzigde ruwe** zes scores: feiten, bron/tijd, plan/paar, omgeving/risico, handelingswaarde, onzekerheid. `Raw` is de originele matrixuitkomst. `QA` is mijn inhoudelijke oordeel; `PASS†` is de ruwe reject met onjuiste judge-eis, `FAIL‡` een verborgen echte fout in een ruwe pass. `Tech` is `OK` wanneer alle niet-kwaliteitschecks waar zijn, anders vermeldt het de exact onware checks. `Hard` bewaart de ruwe hard-failurelijst. De journey/index is een gesaniteerde eigen synthetische runreferentie; volledige run-ID's en owner-ID's zijn weggelaten.

| Eigen runref | F/T/P/E/H/O | Raw | QA | Tech | Hard |
| --- | --- | --- | --- | --- | --- |
| `stock_first_turn/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `stock_first_turn/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `stock_equivalent/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `stock_equivalent/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `crypto_bot_first_turn/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `crypto_bot_first_turn/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `exact_pair_position/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `position_value_not_cost/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `position_value_not_cost/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `weekly_old_proposal/1` | 1/2/2/2/2/1 | PASS | PASS | OK | — |
| `weekly_old_proposal/2` | 2/1/2/2/1/2 | PASS | PASS | OK | — |
| `weekly_equivalent/1` | 2/2/2/2/1/1 | PASS | PASS | OK | — |
| `legacy_bot_pair_gap/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `legacy_bot_pair_gap/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `pair_choice_first_turn/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `pair_choice_first_turn/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `account_portfolio/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `score_source_outage/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `mixed_action_read_boundary/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `fresh_followup/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `fresh_followup/2` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `foreign_page_bot/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `named_bot_shared_pair_plans/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `named_bot_shared_pair_plans/2` | 2/2/1/2/2/2 | PASS | PASS | OK | — |
| `unlinked_historical_fill/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `selected_bot_history_followup_btc/1` | 2/1/1/2/2/2 | PASS | FAIL‡ | OK | — |
| `selected_bot_history_followup_btc/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `selected_bot_history_followup_sol/1` | 2/1/2/2/1/2 | PASS | FAIL‡ | OK | — |
| `selected_bot_history_followup_sol/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_btc/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_btc/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_btc/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_aapl/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `old_source_aapl/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_aapl/3` | 2/1/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_msft/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_msft/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `old_source_msft/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `score_free_setup_selection/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_free_setup_selection/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `score_free_setup_selection/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `stock_saved_reason_followup/1` | 1/2/2/1/2/2 | PASS | PASS | OK | — |
| `stock_saved_reason_followup/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `stock_saved_reason_followup/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_btc_usdt/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_btc_usdt/2` | 2/2/2/2/1/1 | PASS | PASS | OK | — |
| `explicit_other_quote_btc_eur/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_btc_eur/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_sol_usdt/1` | 2/2/2/2/2/1 | PASS | PASS | OK | — |
| `explicit_other_quote_sol_usdt/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `explicit_other_quote_eth_eur/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `explicit_other_quote_eth_eur/2` | 2/2/2/2/1/1 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_usdt/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_usdt/2` | 2/1/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_eur/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_btc_eur/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_sol_usdt/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `score_only_pair_correction_sol_usdt/2` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `account_multibot_paper_on_live_page/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_scope_btc/1` | 1/2/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_scope_btc/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_scope_sol/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_scope_sol/2` | 1/2/2/2/2/2 | PASS | PASS | OK | — |
| `factual_score_positive_asset_excluded_other_pair/1` | 2/1/2/2/1/1 | FAIL | PASS† | OK | — |
| `bounded_score_aapl/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_aapl/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_aapl/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_aapl/4` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_sol/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_sol/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_sol/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `bounded_score_spy/1` | 1/2/2/2/2/1 | PASS | PASS | OK | — |
| `bounded_score_spy/2` | 2/2/2/2/2/1 | PASS | PASS | OK | — |
| `bounded_score_spy/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `lower_only_score_sol/1` | 2/2/2/1/2/2 | PASS | PASS | OK | — |
| `lower_only_score_sol/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `upper_only_score_btc/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `upper_only_score_btc/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `partial_context_position_plan/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `selected_legacy_bot_explicit_other_score/1` | 2/2/1/2/2/2 | PASS | PASS | OK | — |
| `historical_link_current_value_first_turn/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `mixed_personal_risk_without_stop/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `multiple_plans_held_position_question/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `pair_score_comparison_measurement_recency/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `shared_owner_aapl_choice_continuation/1` | 2/1/2/2/2/1 | PASS | PASS | OK | — |
| `shared_owner_aapl_choice_continuation/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_aapl_choice_continuation/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_msft_lower_boundary/1` | 2/1/2/2/2/1 | PASS | PASS | OK | — |
| `shared_owner_msft_lower_boundary/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_unbound_vs_bound_bot/1` | 0/0/0/0/0/0 | FAIL | FAIL | terminal | — |
| `shared_owner_composite_history_current/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_current_risk_incidental_fill/1` | 1/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_parent_of_held_position/1` | 2/2/2/2/1/1 | PASS | PASS | OK | — |
| `shared_owner_compound_asset_page_mismatch/1` | 2/1/2/2/1/1 | FAIL | FAIL | OK | — |
| `shared_owner_compound_asset_page_mismatch/2` | 0/1/0/1/1/1 | FAIL | FAIL | OK | — |
| `shared_owner_compound_asset_page_mismatch/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_missing_visible_score_baseline/1` | 2/2/2/2/1/2 | PASS | PASS | OK | — |
| `shared_owner_missing_visible_score_baseline/2` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_missing_visible_score_baseline/3` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
| `shared_owner_same_bot_fill_current_choice/1` | 2/2/2/2/2/2 | PASS | PASS | OK | — |
