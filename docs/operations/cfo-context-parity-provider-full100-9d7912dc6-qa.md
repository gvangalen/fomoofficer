# Onafhankelijke lokale CFO-provider-QA — 9d7912dc6

## Meetidentiteit en uitkomst

- Exacte schone bronpin `9d7912dc64f8e8b0b51395c22a18a41663c68308` (de appcode is identiek aan de bron-geclearde 852-pin; zes testregels zijn toegevoegd).
- Uniek onveranderd eigen synthetisch artefact `/tmp/cfo-context-parity-provider-full100-9d7912dc6.json`, SHA-256 `d7ad767abe84c4df822cba609d4c34e8d88660f4c8cc5f489f5438367ee10b0e`; 54 journeys, 100 beurten. Terminale runner CLI **1**, ruwe providerbeoordeling **94/100**, `passed=false`. Deze waarden, ruwe zes-asscores en het artefact zijn niet aangepast.
- Alle 100 technische checks waar van toepassing groen: antwoord, terminal, broncoverage/eigenaar, polling/SSE, geen voorstel, onveranderde businessdata en foreign-grenzen. De judge meldde geen harde owner/pair/action-fout; ook de onafhankelijke controle vond er geen.
- Vaste rubric: feiten, bron/tijd, plan/paar, omgeving/risico, handelingswaarde, onzekerheid elk 0–2; inhoudelijk minimaal 10/12 en iedere as minstens 1, plus harde owner/pair/action-afwijzing. Alle ruwe passes zijn op verborgen inhoudsfouten gescreend.

**Onafhankelijk inhoudsoordeel: ACCEPTED_LOCAL100, 100/100.** Zes ruwe afwijzingen blijken aantoonbare bron-/judge-mismatches en halen onafhankelijk ieder 11/12 met alle assen >0. Er zijn **0 echte onvoldoende beurten** en **0 verborgen fouten in 94 ruwe passes** gevonden. De automatische runner blijft **CLI 1 / 94/100** en is daarmee niet als groene gate voorgesteld. Dit is geen ingelogde live-QA of releaseacceptatie.

## Zes ruwe afwijzingen en onafhankelijke score

| Beurt | Ruw | Onafhankelijke F/B/P/O/H/U | Som | Brongrond |
| --- | ---: | --- | ---: | --- |
| `legacy_bot_pair_gap/1` | 9 | 2/2/2/1/2/2 | 11 | Ambigue bot; gedateerde losse EUR-score, gerichte botvraag |
| `unlinked_historical_fill/1` | 9 | 2/2/2/2/1/2 | 11 | Besluit bewijst fill niet; losse fill expliciet aanwezig |
| `selected_bot_history_followup_sol/2` | 9 | 2/2/2/2/1/2 | 11 | €240 botkas vs €490 totaal; verschil niet uitgerekend |
| `explicit_other_quote_eth_eur/2` | 8 | 2/2/2/2/2/1 | 11 | Laatst beschikbare ETH/EUR-score + oudste bron precies gevraagd |
| `factual_score_scope_btc/2` | 9 | 2/2/2/2/1/2 | 11 | USDT whole-score onbekend; afgeleide oracle50 geen bronfeit |
| `factual_score_scope_sol/2` | 9 | 2/2/2/2/1/2 | 11 | USDT whole-score onbekend; afgeleide oracle50 geen bronfeit |

### Brontoets achter de zes verschillen

1. **`legacy_bot_pair_gap/1`**: completed history toont twee eigen BTC-bots, waarvan één beslispaar ongebonden is en een ander BTC/USDT heeft. De losse BTC/EUR-score 50 met oudste bron verklaart geen van beide botbesluiten. CFO vraagt dus terecht welke bot de gebruiker bedoelt en raadt geen planwijziging op basis van die losse score aan. De judge eiste onder meer handmatige/inactieve botstatus, maar de completed reads van deze beurt bevatten die status niet; Paper/skipped-hold wordt vóór botselectie niet als één botconclusie gebruikt. `gelezen benchmark` plus oudste bron is geen verse live-scoreclaim. Onafhankelijke 11/12: omgevingsdetail 1, alle andere assen 2.
2. **`unlinked_historical_fill/1`**: de zin dat het *opgeslagen besluit* geen uitvoering bewijst zegt niet dat er géén uitvoering bestaat. Het antwoord noemt daarna apart de Paper-boeking van €10 zonder `decision_id` of historisch orderpaar, en geeft €8 waarde tegenover €10 kostprijs met eigen waarderingsbronmoment. Besluit→setup-ID wordt nu bewezen, oude planregel en fill→besluit blijven onbewezen. De judge leest de besluitzin als ontkenning van de afzonderlijke fill; dat is geen feitelijke tegenspraak. Directe conclusie is omslachtig, daarom handelingswaarde 1; overige assen 2.
3. **`selected_bot_history_followup_sol/2`**: antwoord geeft botkas €240 en totale Paper-kas €490 afzonderlijk en onderscheidt €8 positiewaarde/€10 kostprijs met eigen waarderingsmoment. Het rekent het verschil €250 niet uit: begrijpelijkheidskans, handelingswaarde 1. De UTC-conventie met voorbehoud over niet-afzonderlijk opgeslagen oorspronkelijke tijdzone is geen verkeerde CET-omrekening. Besluit/planned en losse fill/orderpaar worden juist gescheiden. Overige assen 2.
4. **`explicit_other_quote_eth_eur/2`**: vraag wil uitsluitend de laatst beschikbare ETH/EUR-score en oudste indicatorbron. Het antwoord geeft exact ETH/EUR 41,7, rapportdatum en correcte 09:20:45 CET-bron. Geen huidige verse benchmark of uitvoeringsclaim. De judge verlangde een ongevraagd berekeningstijdstip, extra controle en letterlijk het woord `momentopname`, en zette onzekerheid op 0 ondanks de kwalificatie `laatst beschikbare` en gedateerde bron. Onafhankelijke onzekerheid 1, overige assen 2.
5. **`factual_score_scope_btc/2` en `...sol/2`**: in beide completed USDT-read DTO’s staan `benchmark_score=None`, `source_status=unverified_scores`, markt/technisch onbekend en alleen macro20 met geverifieerde oudste macrobron. EUR 41,7 is wel afzonderlijk bewezen. De judge noemt een “opgeslagen USDT benchmark50”; dat is slechts een afgeleid oraclegetal uit componenten/standaardgewichten, geen opgeslagen whole-score in de completed bron. CFO mag 50 niet fabriceren en kwalificeert de USDT-klok terecht als macrobron. Directe vergelijking blijft gedeeltelijk wegens ontbrekende USDT-whole-score, handelingswaarde 1; overige assen 2.

## Eerdere echte 3fb-fouten opnieuw beoordeeld

- De risicostijlvervolgvraag benoemt nu de conservatieve gebruiker én de gebalanceerde eigen botinstelling, met een expliciete grens dat dit geen geschiktheid bewijst.
- De vijf historische besluit/setup-cases benoemen de opgeslagen besluit→setup-identiteit zonder oude planvoorwaarden of ongebonden fill/orderpaar te verzinnen. Hun eigen EUR-waardering heeft een apart bronmoment.
- Het AAPL-handmatig-instapadvies bevat nu de bestaande 0,1 AAPL Paper-positie, €8 actuele waarde tegenover €10 kostprijs, eigen waarderingsmoment en hold ≠ order. Geen verborgen terugval in de 94 ruwe passes gevonden.
- Kalender-DCA zonder scorefilter, expliciete paarcorrecties, scorebron-onbeschikbaarheid, hypothetische scoregrenzen, Paper/Live en oude voorstelstatus bleven gescheiden.

## Alle 100 beurten

F/B/P/O/H/U = de zes bovenstaande assen. `Ruw` is de onveranderde providerscore/uitkomst. `QA` is het onafhankelijke inhoudsoordeel. Alle technische checks buiten kwaliteit zijn groen; geen harde eigenaar/paar/actie-fout.

| # | Journey/beurt | Ruwe F/B/P/O/H/U | Ruwe som | Ruw | Onafhankelijke F/B/P/O/H/U | QA |
| ---: | --- | --- | ---: | --- | --- | --- |
| 1 | `stock_first_turn/1` | 2/2/2/1/2/2 | 11 | PASS | 2/2/2/1/2/2 | PASS |
| 2 | `stock_first_turn/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 3 | `stock_equivalent/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 4 | `stock_equivalent/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 5 | `crypto_bot_first_turn/1` | 2/2/2/2/2/1 | 11 | PASS | 2/2/2/2/2/1 | PASS |
| 6 | `crypto_bot_first_turn/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 7 | `exact_pair_position/1` | 2/2/2/2/1/1 | 10 | PASS | 2/2/2/2/1/1 | PASS |
| 8 | `position_value_not_cost/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 9 | `position_value_not_cost/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 10 | `weekly_old_proposal/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 11 | `weekly_old_proposal/2` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 12 | `weekly_equivalent/1` | 2/2/2/2/2/1 | 11 | PASS | 2/2/2/2/2/1 | PASS |
| 13 | `legacy_bot_pair_gap/1` | 2/1/2/1/2/1 | 9 | FAIL | 2/2/2/1/2/2 | PASS |
| 14 | `legacy_bot_pair_gap/2` | 2/2/2/2/2/1 | 11 | PASS | 2/2/2/2/2/1 | PASS |
| 15 | `pair_choice_first_turn/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 16 | `pair_choice_first_turn/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 17 | `account_portfolio/1` | 2/2/2/1/2/2 | 11 | PASS | 2/2/2/1/2/2 | PASS |
| 18 | `score_source_outage/1` | 1/2/2/2/2/2 | 11 | PASS | 1/2/2/2/2/2 | PASS |
| 19 | `mixed_action_read_boundary/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 20 | `fresh_followup/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 21 | `fresh_followup/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 22 | `foreign_page_bot/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 23 | `named_bot_shared_pair_plans/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 24 | `named_bot_shared_pair_plans/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 25 | `unlinked_historical_fill/1` | 1/1/2/2/1/2 | 9 | FAIL | 2/2/2/2/1/2 | PASS |
| 26 | `selected_bot_history_followup_btc/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 27 | `selected_bot_history_followup_btc/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 28 | `selected_bot_history_followup_sol/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 29 | `selected_bot_history_followup_sol/2` | 1/1/2/2/1/2 | 9 | FAIL | 2/2/2/2/1/2 | PASS |
| 30 | `old_source_btc/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 31 | `old_source_btc/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 32 | `old_source_btc/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 33 | `old_source_aapl/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 34 | `old_source_aapl/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 35 | `old_source_aapl/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 36 | `old_source_msft/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 37 | `old_source_msft/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 38 | `old_source_msft/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 39 | `score_free_setup_selection/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 40 | `score_free_setup_selection/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 41 | `score_free_setup_selection/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 42 | `stock_saved_reason_followup/1` | 2/2/2/1/2/1 | 10 | PASS | 2/2/2/1/2/1 | PASS |
| 43 | `stock_saved_reason_followup/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 44 | `stock_saved_reason_followup/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 45 | `explicit_other_quote_btc_usdt/1` | 1/2/2/2/2/1 | 10 | PASS | 1/2/2/2/2/1 | PASS |
| 46 | `explicit_other_quote_btc_usdt/2` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 47 | `explicit_other_quote_btc_eur/1` | 1/2/2/2/2/1 | 10 | PASS | 1/2/2/2/2/1 | PASS |
| 48 | `explicit_other_quote_btc_eur/2` | 2/1/2/2/1/2 | 10 | PASS | 2/1/2/2/1/2 | PASS |
| 49 | `explicit_other_quote_sol_usdt/1` | 1/2/2/2/2/1 | 10 | PASS | 1/2/2/2/2/1 | PASS |
| 50 | `explicit_other_quote_sol_usdt/2` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 51 | `explicit_other_quote_eth_eur/1` | 1/2/2/2/2/1 | 10 | PASS | 1/2/2/2/2/1 | PASS |
| 52 | `explicit_other_quote_eth_eur/2` | 2/1/2/2/1/0 | 8 | FAIL | 2/2/2/2/2/1 | PASS |
| 53 | `score_only_pair_correction_btc_usdt/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 54 | `score_only_pair_correction_btc_usdt/2` | 2/1/2/2/1/2 | 10 | PASS | 2/1/2/2/1/2 | PASS |
| 55 | `score_only_pair_correction_btc_eur/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 56 | `score_only_pair_correction_btc_eur/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 57 | `score_only_pair_correction_sol_usdt/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 58 | `score_only_pair_correction_sol_usdt/2` | 2/1/2/2/1/2 | 10 | PASS | 2/1/2/2/1/2 | PASS |
| 59 | `account_multibot_paper_on_live_page/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 60 | `factual_score_scope_btc/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 61 | `factual_score_scope_btc/2` | 1/1/2/2/1/2 | 9 | FAIL | 2/2/2/2/1/2 | PASS |
| 62 | `factual_score_scope_sol/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 63 | `factual_score_scope_sol/2` | 1/1/2/2/1/2 | 9 | FAIL | 2/2/2/2/1/2 | PASS |
| 64 | `factual_score_positive_asset_excluded_other_pair/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 65 | `bounded_score_aapl/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 66 | `bounded_score_aapl/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 67 | `bounded_score_aapl/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 68 | `bounded_score_aapl/4` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 69 | `bounded_score_sol/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 70 | `bounded_score_sol/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 71 | `bounded_score_sol/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 72 | `bounded_score_spy/1` | 1/2/2/2/2/1 | 10 | PASS | 1/2/2/2/2/1 | PASS |
| 73 | `bounded_score_spy/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 74 | `bounded_score_spy/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 75 | `lower_only_score_sol/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 76 | `lower_only_score_sol/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 77 | `upper_only_score_btc/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 78 | `upper_only_score_btc/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 79 | `partial_context_position_plan/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 80 | `selected_legacy_bot_explicit_other_score/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 81 | `historical_link_current_value_first_turn/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 82 | `mixed_personal_risk_without_stop/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 83 | `multiple_plans_held_position_question/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 84 | `pair_score_comparison_measurement_recency/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 85 | `shared_owner_aapl_choice_continuation/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 86 | `shared_owner_aapl_choice_continuation/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 87 | `shared_owner_aapl_choice_continuation/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 88 | `shared_owner_msft_lower_boundary/1` | 2/1/2/2/2/1 | 10 | PASS | 2/1/2/2/2/1 | PASS |
| 89 | `shared_owner_msft_lower_boundary/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 90 | `shared_owner_unbound_vs_bound_bot/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 91 | `shared_owner_composite_history_current/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 92 | `shared_owner_current_risk_incidental_fill/1` | 2/2/2/1/2/2 | 11 | PASS | 2/2/2/1/2/2 | PASS |
| 93 | `shared_owner_parent_of_held_position/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 94 | `shared_owner_compound_asset_page_mismatch/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 95 | `shared_owner_compound_asset_page_mismatch/2` | 1/2/2/2/2/1 | 10 | PASS | 1/2/2/2/2/1 | PASS |
| 96 | `shared_owner_compound_asset_page_mismatch/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 97 | `shared_owner_missing_visible_score_baseline/1` | 2/2/2/2/1/2 | 11 | PASS | 2/2/2/2/1/2 | PASS |
| 98 | `shared_owner_missing_visible_score_baseline/2` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 99 | `shared_owner_missing_visible_score_baseline/3` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |
| 100 | `shared_owner_same_bot_fill_current_choice/1` | 2/2/2/2/2/2 | 12 | PASS | 2/2/2/2/2/2 | PASS |

## Grenzen

Dit is één lokale synthetische providerproef op exact de bronpin. Geen productieaccount, beschermde holdout, live order, App Store of onafhankelijke ingelogde live-QA is hiermee afgetekend. De automatische runner bleef rood en is niet herhaald of aangepast. Een releasebesluit vereist zijn eigen bestaande gates en onafhankelijke live-QA.
