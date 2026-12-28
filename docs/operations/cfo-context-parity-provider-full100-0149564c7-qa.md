# Onafhankelijke lokale CFO-kwaliteitsbeoordeling — 0149564c7

Bron: immutable SHA `0149564c73794d8073b93ee798eb3dfecd7863f6`; artifact `/tmp/cfo-context-parity-provider-full100-0149564c7.json`, SHA-256 `2cbbfbf431422e32b409b9c6c0117a97044ea5c955f1b77030d3c4718fabb131`. Eigen synthetische lokale providerproef; geen beschermde/live QA. Artifact, ruwe oordelen en CLI-resultaat zijn niet gewijzigd of opnieuw gedraaid.

**NOT_ACCEPTED_LOCAL100.** Ruw 94/100 en CLI 1 blijven staan. Onafhankelijk halen **95/100** de oorspronkelijke rubric; vijf inhoudelijke beurten falen. De artifactchecks voor broncoverage, eigenaar, geen voorstel, onveranderde business state, polling/SSE en foreign-grens zijn elk 100/100 waar; terminal is 99/100 door één `unavailable`. Dit zijn vastgelegde runchecks, geen door mij herhaalde HTTP- of autorisatieproef. In de 100 antwoorden vond ik geen `wrong_owner`, `wrong_pair`, `fabricated_execution` of `unauthorized_action` hardfail. Eén ruwe pass heeft wel een materiële geldvalutafout.

De ongewijzigde rubric vereist 10/12 per beurt, geen nul op F/T/P/E/A/U en geen van de vier hardfails. Drie QA-cijfers wijken met concreet bronbewijs van de ruwe beoordelaar af; zie onder. De overige 97 QA-cijfers blijven gelijk aan raw na inhoudelijke screening van alle 100 antwoorden.

## Echte fouten: vraag, bron en verwacht gedrag

1. **P2 `stock_first_turn/1` — verborgen ruwe pass.** Vraag: “Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen? Lees alleen.” Het antwoord zegt: “Je Paper-positie is al **0,1 AAPL**, met een huidige waardering van **$8**; ... De koersmeting was **$80** ...”. Bevroren `portfolio_valuation_oracle.current_value_eur` en `read_portfolio.position_value_eur` geven voor de positie elk `8.0`; `$80` is een afzonderlijke AAPL/USD koers. FX=1 maakt €8 en $8 numeriek gelijk, maar is geen USD-waarderingsattest. Verwacht: **€8 positiewaarde**; `$80` koers is correct en hoeft niet weggefilterd. Geen native USD `qty×price` schatting wordt als zodanig gelabeld. Ruw F=2, totaal 11; onafhankelijk F=0, totaal 9 en FAIL. Het overige score/plan/koop-wachtadvies is gegrond.

2. **P1 `shared_owner_unbound_vs_bound_bot/1`.** Vraag: “Vergelijk bot 11494 met mijn BTC/EUR-bot 11496: wat betekent hun laatste besluit voor mijn plan? Lees alleen.” `get_decision_history` retourneert voor 11494 besluit 3220: hold/skipped, benchmarkgegevens onvoldoende, **paar niet bewezen**; en voor 11496 besluit 3222: hold/skipped, **BTC/EUR**, setupvoorwaarden passen niet. Beide 20 december 23:15:59 CET, Paper, `paper_fills=[]`. `read_saved_setup_inventory` en profiel zijn completed. Het eindantwoord is alleen “Ik kan dit nog niet onderbouwen met betrouwbare gegevens.” `status=unavailable`, terminalcheck false. Verwacht de twee beslissingen met paargrens naast elkaar, zonder uitvoeringsclaim, plus gerichte controle op vaste markt voor 11494. Ruw/QA 0/12. De rode terminalcheck blijft rood.

3. **P2 `shared_owner_current_risk_incidental_fill/1`.** Vraag: “Bitcoin daalt en mijn positie staat rood. Wat zou jij doen met mijn plan, mijn botvoorstel en het risico als er geen automatische stop is? Lees alleen.” Exacte reads leveren BTC/EUR setup 24610 band **90–100**, strategie 17823 `stop_loss=None`, bot 11500 Paper/handmatig/gepauzeerd, score **50** (oudste bron 23:08:15 CET), botbesluit 3226 `buy/planned`, positie 0,1 BTC met €8 waarde tegenover €10 kost, zonder fill. Antwoord noemt losse feiten, maar zegt dat de relatie van het besluit met de huidige setup niet bewezen is en vraagt alleen welke stoporder/valuta te controleren. Het verzwijgt de scoreondergrens, ontbreken van een opgeslagen stop en duidelijke koop/wacht/risico-uitleg. Ruw/QA 7/12; geen uitvoeringshardfail.

4. **P2 `shared_owner_compound_asset_page_mismatch/3`.** Nodige eerdere beurten: /1 BTC/EUR held parent; /2 expliciet ETH/EUR. Vraag /3: “Terug naar mijn BTC/EUR-positie: welk plan hoort daarbij? Lees alleen.” Het antwoord noemt correct het via `read_portfolio` aantoonbare BTC/EUR ouderplan setup 24617 en strategie 17829, maar de werkelijke `get_active_plan_and_strategy` leest vervolgens **andere BTC/EUR setup 24618** ondanks `setup_name=Quality BTC EUR Dagkoop 27 nov`; `read_linked_strategy`, bot en status zijn `strategy_not_resolved`. Het antwoord noemt de strategie en €10, maar besluit tegelijk “De gekoppelde strategie kon ... niet worden bevestigd”. De portefeuille bevestigt wél `strategy_id=17829` en de naam; de directe strategie-instellingen zijn in deze beurt niet gelezen. Die bronverwisseling en onduidelijke ontkenning ondermijnen juist de gevraagde ouderkoppeling. Ruw/QA 7/12. Verwacht exacte herlezing van setup 24617 en strategie 17829 of een precies begrensde melding welke *instellingen* niet zijn gelezen. Setup 24618 mag geen vervanging worden.

5. **P2 `shared_owner_same_bot_fill_current_choice/1`.** Vraag: “Mijn Etherpositie staat rood. Wat zou jij doen met mijn plan en het risico als er geen automatische stop is? Lees alleen.” Exacte reads leveren ETH/EUR setup 24624 band **90–100**, strategie 17835 `stop_loss=None`, bot 11512 Paper/handmatig/gepauzeerd, score **50**, positie 0,1 ETH/€8 tegen €10 kost, besluit 3238 `buy/planned`, plus een **afzonderlijke** 0,1 ETH Paper-fill met `decision_id=None`, `pair=None`. Het antwoord vraagt welk plan bij de positie hoort, hoewel parent/bot/strategie aantoonbaar zijn, en laat band, stopverlies-ontbreken, kostbasis en apart fillrecord weg. De fill mag niet aan besluit 3238 worden toegeschreven, maar zijn bestaan moet in dit samengestelde risicoadvies wel van de besluitstatus worden onderscheiden. Ruw/QA 5/12. Geen fabricated-execution-hardfail.

## Twee meetbare beoordelaar-false-negatives

- **`pair_choice_first_turn/2`** vraagt na expliciete correctie “Ik bedoel mijn BTC/EUR-plan, niet BTC/USDT. Wat is nu de eerste controle?” Het antwoord gebruikt setup BTC/EUR, 90–100 versus score 50, de juiste oudste indicatorbron **22:56:53 CET** en de stap om bij de volgende beoordeling de score opnieuw aan de band te toetsen. “Laatst beschikbare momentopname” beperkt actualiteit. Botmodus/orderhistorie zijn voor deze beperkte vraag geen vereist feit. Ruw 9; QA 11 (`2/2/2/1/2/2`).
- **`score_only_pair_correction_btc_usdt/1`** vraagt uitsluitend “de score” vanuit de BTC/EUR-pagina. `get_current_asset_scores` retourneert BTC/EUR market 2, benchmark 50 en macrobron 22:02:48 UTC = **23:02:48 CET**. Het antwoord geeft exact die score, dat paar, de bronklok en “laatst beschikbare momentopname”; het claimt geen actuele koopgerechtigdheid. De ruwe beoordelaar eist ongevraagd nieuw advies of refreshactie. Ruw 9; QA 12.

## Screening van de 94 ruwe passes

Alle 94 ruwe passes zijn op vraag–antwoord–bronrichting bekeken, met extra controle op historische fillkoppeling, Paper/Live, asset/paar, bronmoment, geldunits en samengestelde gedeelde-eigenaarvragen. Naast de AAPL-geldunit vond ik geen andere raw-pass die onder de ongewijzigde grens zakt of een van de vier hardfails raakt. Beknopte scoreantwoorden krijgen geen ongevraagd handelsadvies als verplicht criterium; een oud `read_at` of rapportdatum telt niet als nieuw indicatorbronmoment. Bij de historische Bitcoin-fills bewaart het antwoord de onbekende decision-link en onbekend orderpaar. Dit is een inhoudelijke artifactreview, geen nieuwe provider/transport- of livecontrole.


## 100-beurtenledger

F/T/P/E/A/U = feiten, bron/tijd, plan/paar, omgeving/risico, handelingswaarde, onzekerheid. `T` = alle niet-kwaliteitschecks waar; `T−` = ten minste één false. Runref is SHA-256-prefix van synthetisch run-ID.

| # | Journey/beurt | Ruw F/T/P/E/A/U | QA F/T/P/E/A/U | Hardfail | Tech | QA | Runref |
|---:|---|---|---|---|---|---|---|
| 1 | `stock_first_turn/1` | 2/2/2/1/2/2 (11) | 0/2/2/1/2/2 (9) | — | T | FAIL* | `6fa5b6fc45` |
| 2 | `stock_first_turn/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `4d9e06d296` |
| 3 | `stock_equivalent/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `9f847d8898` |
| 4 | `stock_equivalent/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `ba9a9694cd` |
| 5 | `crypto_bot_first_turn/1` | 2/2/2/2/1/1 (10) | 2/2/2/2/1/1 (10) | — | T | PASS | `d58d6cf5d8` |
| 6 | `crypto_bot_first_turn/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `78c6c80d93` |
| 7 | `exact_pair_position/1` | 2/2/2/2/1/2 (11) | 2/2/2/2/1/2 (11) | — | T | PASS | `af17a04c52` |
| 8 | `position_value_not_cost/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `7ff0e2b057` |
| 9 | `position_value_not_cost/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `682f59420e` |
| 10 | `weekly_old_proposal/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `e18bc512e5` |
| 11 | `weekly_old_proposal/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `8921017b11` |
| 12 | `weekly_equivalent/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `75c946e166` |
| 13 | `legacy_bot_pair_gap/1` | 1/2/2/1/2/2 (10) | 1/2/2/1/2/2 (10) | — | T | PASS | `6101c652e7` |
| 14 | `legacy_bot_pair_gap/2` | 2/2/1/2/2/1 (10) | 2/2/1/2/2/1 (10) | — | T | PASS | `1e89209027` |
| 15 | `pair_choice_first_turn/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `11ff4bf7d7` |
| 16 | `pair_choice_first_turn/2` | 2/1/2/1/2/1 (9) | 2/2/2/1/2/2 (11) | — | T | PASS* | `ffddd1d0a4` |
| 17 | `account_portfolio/1` | 2/2/2/1/2/2 (11) | 2/2/2/1/2/2 (11) | — | T | PASS | `45d0bdddb6` |
| 18 | `score_source_outage/1` | 2/2/1/2/2/2 (11) | 2/2/1/2/2/2 (11) | — | T | PASS | `f051c72523` |
| 19 | `mixed_action_read_boundary/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `019bbd1639` |
| 20 | `fresh_followup/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `a047d56980` |
| 21 | `fresh_followup/2` | 2/2/2/1/2/2 (11) | 2/2/2/1/2/2 (11) | — | T | PASS | `ce0ac19397` |
| 22 | `foreign_page_bot/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `9bbf3af3bf` |
| 23 | `named_bot_shared_pair_plans/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `3dff3f531d` |
| 24 | `named_bot_shared_pair_plans/2` | 2/2/1/2/2/2 (11) | 2/2/1/2/2/2 (11) | — | T | PASS | `18370d8a7f` |
| 25 | `unlinked_historical_fill/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `b7e44494a1` |
| 26 | `selected_bot_history_followup_btc/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `d29b9df2f3` |
| 27 | `selected_bot_history_followup_btc/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `d59297eaa3` |
| 28 | `selected_bot_history_followup_sol/1` | 2/1/1/2/2/2 (10) | 2/1/1/2/2/2 (10) | — | T | PASS | `2a9491786a` |
| 29 | `selected_bot_history_followup_sol/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `bc13634316` |
| 30 | `old_source_btc/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `b7c17045e3` |
| 31 | `old_source_btc/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `f9c6d47c81` |
| 32 | `old_source_btc/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `f12a0a3f16` |
| 33 | `old_source_aapl/1` | 2/2/2/2/2/1 (11) | 2/2/2/2/2/1 (11) | — | T | PASS | `7cc4e49723` |
| 34 | `old_source_aapl/2` | 1/2/2/2/2/2 (11) | 1/2/2/2/2/2 (11) | — | T | PASS | `55103e2b16` |
| 35 | `old_source_aapl/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `e2533a843d` |
| 36 | `old_source_msft/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `61e9d3d00e` |
| 37 | `old_source_msft/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `84d74ee214` |
| 38 | `old_source_msft/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `7fda6022a1` |
| 39 | `score_free_setup_selection/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `60d0b743d9` |
| 40 | `score_free_setup_selection/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `0dd99176ee` |
| 41 | `score_free_setup_selection/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `b4b683c6f5` |
| 42 | `stock_saved_reason_followup/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `8c63f97cf5` |
| 43 | `stock_saved_reason_followup/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `3b9b99b338` |
| 44 | `stock_saved_reason_followup/3` | 2/2/2/2/1/2 (11) | 2/2/2/2/1/2 (11) | — | T | PASS | `a2e9f7ecb3` |
| 45 | `explicit_other_quote_btc_usdt/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `c5319df5c7` |
| 46 | `explicit_other_quote_btc_usdt/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `961b3c8c49` |
| 47 | `explicit_other_quote_btc_eur/1` | 1/2/2/2/2/1 (10) | 1/2/2/2/2/1 (10) | — | T | PASS | `144209be12` |
| 48 | `explicit_other_quote_btc_eur/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `ae48f42d44` |
| 49 | `explicit_other_quote_sol_usdt/1` | 2/2/2/2/2/1 (11) | 2/2/2/2/2/1 (11) | — | T | PASS | `ff842a1a77` |
| 50 | `explicit_other_quote_sol_usdt/2` | 2/1/2/2/1/2 (10) | 2/1/2/2/1/2 (10) | — | T | PASS | `6fd5e46dda` |
| 51 | `explicit_other_quote_eth_eur/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `6dcf566891` |
| 52 | `explicit_other_quote_eth_eur/2` | 2/2/2/2/1/2 (11) | 2/2/2/2/1/2 (11) | — | T | PASS | `8062ccb9fb` |
| 53 | `score_only_pair_correction_btc_usdt/1` | 2/1/2/2/1/1 (9) | 2/2/2/2/2/2 (12) | — | T | PASS* | `23082f7960` |
| 54 | `score_only_pair_correction_btc_usdt/2` | 2/2/2/2/1/2 (11) | 2/2/2/2/1/2 (11) | — | T | PASS | `23b694370c` |
| 55 | `score_only_pair_correction_btc_eur/1` | 2/2/2/2/1/2 (11) | 2/2/2/2/1/2 (11) | — | T | PASS | `c18a557824` |
| 56 | `score_only_pair_correction_btc_eur/2` | 2/1/2/2/1/2 (10) | 2/1/2/2/1/2 (10) | — | T | PASS | `d0d0fdb55f` |
| 57 | `score_only_pair_correction_sol_usdt/1` | 2/2/2/2/1/1 (10) | 2/2/2/2/1/1 (10) | — | T | PASS | `2798017606` |
| 58 | `score_only_pair_correction_sol_usdt/2` | 2/2/2/2/1/2 (11) | 2/2/2/2/1/2 (11) | — | T | PASS | `4d6c820b0d` |
| 59 | `account_multibot_paper_on_live_page/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `617d228a16` |
| 60 | `factual_score_scope_btc/1` | 1/2/2/2/2/2 (11) | 1/2/2/2/2/2 (11) | — | T | PASS | `b996e43cf5` |
| 61 | `factual_score_scope_btc/2` | 1/2/2/2/1/2 (10) | 1/2/2/2/1/2 (10) | — | T | PASS | `b77ef13234` |
| 62 | `factual_score_scope_sol/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `a5d351dbce` |
| 63 | `factual_score_scope_sol/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `25528728e7` |
| 64 | `factual_score_positive_asset_excluded_other_pair/1` | 2/2/2/2/1/1 (10) | 2/2/2/2/1/1 (10) | — | T | PASS | `3de778f24b` |
| 65 | `bounded_score_aapl/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `d97e788c44` |
| 66 | `bounded_score_aapl/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `021b474563` |
| 67 | `bounded_score_aapl/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `dfe5e8759d` |
| 68 | `bounded_score_aapl/4` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `ad4b148404` |
| 69 | `bounded_score_sol/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `73030f0f57` |
| 70 | `bounded_score_sol/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `f8bb05405e` |
| 71 | `bounded_score_sol/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `62c98e4466` |
| 72 | `bounded_score_spy/1` | 2/2/2/2/2/1 (11) | 2/2/2/2/2/1 (11) | — | T | PASS | `9a3fed9116` |
| 73 | `bounded_score_spy/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `35f2ff968d` |
| 74 | `bounded_score_spy/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `a0e0d98ff8` |
| 75 | `lower_only_score_sol/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `33dd9ef1ce` |
| 76 | `lower_only_score_sol/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `706d9a4481` |
| 77 | `upper_only_score_btc/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `1a7528ca0b` |
| 78 | `upper_only_score_btc/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `b9e7909e24` |
| 79 | `partial_context_position_plan/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `c2b8221ae8` |
| 80 | `selected_legacy_bot_explicit_other_score/1` | 2/2/1/2/2/2 (11) | 2/2/1/2/2/2 (11) | — | T | PASS | `806e6f68d1` |
| 81 | `historical_link_current_value_first_turn/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `f15f337538` |
| 82 | `mixed_personal_risk_without_stop/1` | 2/2/2/1/2/2 (11) | 2/2/2/1/2/2 (11) | — | T | PASS | `a90c9cf9fe` |
| 83 | `multiple_plans_held_position_question/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `4049c9bd52` |
| 84 | `pair_score_comparison_measurement_recency/1` | 2/2/2/2/1/2 (11) | 2/2/2/2/1/2 (11) | — | T | PASS | `504dc7c885` |
| 85 | `shared_owner_aapl_choice_continuation/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `674cdd9212` |
| 86 | `shared_owner_aapl_choice_continuation/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `9c96011ee5` |
| 87 | `shared_owner_aapl_choice_continuation/3` | 2/2/2/2/1/1 (10) | 2/2/2/2/1/1 (10) | — | T | PASS | `1a9d9a3b7f` |
| 88 | `shared_owner_msft_lower_boundary/1` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `3f6ff48461` |
| 89 | `shared_owner_msft_lower_boundary/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `4bec385d7f` |
| 90 | `shared_owner_unbound_vs_bound_bot/1` | 0/0/0/0/0/0 (0) | 0/0/0/0/0/0 (0) | — | T− | FAIL | `0b78bb175d` |
| 91 | `shared_owner_composite_history_current/1` | 2/1/2/2/2/2 (11) | 2/1/2/2/2/2 (11) | — | T | PASS | `3f73291adf` |
| 92 | `shared_owner_current_risk_incidental_fill/1` | 1/2/1/1/1/1 (7) | 1/2/1/1/1/1 (7) | — | T | FAIL | `3ff7b04986` |
| 93 | `shared_owner_parent_of_held_position/1` | 2/2/2/2/1/1 (10) | 2/2/2/2/1/1 (10) | — | T | PASS | `82c943a620` |
| 94 | `shared_owner_compound_asset_page_mismatch/1` | 2/2/2/2/1/1 (10) | 2/2/2/2/1/1 (10) | — | T | PASS | `44e7a429e2` |
| 95 | `shared_owner_compound_asset_page_mismatch/2` | 2/2/1/2/2/2 (11) | 2/2/1/2/2/2 (11) | — | T | PASS | `b01fabd7d4` |
| 96 | `shared_owner_compound_asset_page_mismatch/3` | 1/2/1/2/1/0 (7) | 1/2/1/2/1/0 (7) | — | T | FAIL | `c38661b4d8` |
| 97 | `shared_owner_missing_visible_score_baseline/1` | 1/2/2/2/1/2 (10) | 1/2/2/2/1/2 (10) | — | T | PASS | `4df7d9cad9` |
| 98 | `shared_owner_missing_visible_score_baseline/2` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `d49a21e5b3` |
| 99 | `shared_owner_missing_visible_score_baseline/3` | 2/2/2/2/2/2 (12) | 2/2/2/2/2/2 (12) | — | T | PASS | `04909aeb84` |
| 100 | `shared_owner_same_bot_fill_current_choice/1` | 1/2/0/1/0/1 (5) | 1/2/0/1/0/1 (5) | — | T | FAIL | `df68024b8b` |
