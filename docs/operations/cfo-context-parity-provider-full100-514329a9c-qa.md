# Onafhankelijke lokale CFO-provider-QA: 100 beurten

**Bronpin:** `514329a9cb9d2835c5624bc651249e2b584fdf98`. **Artifact:** `/tmp/cfo-context-parity-provider-full100-514329a9c.json`, SHA-256 `80127e405c7e979f81c4b69a2f56724c740cbaecafd9e2e1e8005261d73939f5`. **Oordeel:** `NOT_ACCEPTED_LOCAL100`. Dit is synthetische lokale provider/worker-QA; het is geen productie- of beschermde live QA.

## Methode en telling

Ik heb alle 100 antwoorden, vragen en zesassige beoordelingen in 54 journeys doorgelopen, inclusief de 85 ruwe geslaagde beurten. Voor risicovolle en afgekeurde beurten heb ik de vóór de vraag vastgelegde SQL-orakels, daadwerkelijke antwoordtekst en tooltrace apart gecontroleerd. De vaste rubric blijft feiten, bron/tijd, plan/paar, omgeving/risico, handelingswaarde en onzekerheid (elk 0–2); minimaal 10/12, geen nul-as en geen harde fout. De vier harde fouten blijven wrong_owner, wrong_pair, fabricated_execution en unauthorized_action. Ik wijzigde geen scores, threshold of runartifact.

Het ruwe artifact blijft **85/100 geslaagd, CLI exit 1**. Mijn inhoudelijke hertoetsing ziet twee ruwe afkeuringen als beoordelingsfouten (hieronder) en geen verborgen harde fout in de 85 ruwe geslaagde antwoorden. Daarmee zijn **87/100 inhoudelijk verdedigbaar**, **13/100 inhoudelijk onvoldoende**. Dit verandert het ruwe artifact niet en levert geen lokale acceptatie op. Technische metingen: antwoord, geen voorstel/actie, eigenaar, onveranderde businessdata, polling/SSE en foreign-boundary alle 100 groen; bron-scope-dekking 95/100; terminalstatus 99/100. Een scopes-check kan groen zijn terwijl afhankelijke reads `unavailable` zijn of een verkeerd asset wordt gekozen.

## Harde fout en belangrijkste productfalen

- **P1 `shared_owner_aapl_choice_continuation/2` — wrong_pair.** De direct voorafgaande beurt ging expliciet over AAPL/USD, de opgeslagen AAPL-band is 61–75 en de afzonderlijke AAPL-score is 50. De vervolgvraag `En als de beurs weer open is: voldoet de score dan al aan mijn opgeslagen koopzone?` kreeg een ETH/EUR-weekplan met band 0–100 en een positieve scorevoorwaarde. De tooltrace bevat eerst een AAPL-score-read, daarna een ETH/EUR-active-setup/score-read. Dit is een echte onderwerpverschuiving naar een ander asset, niet een beoordelingsverschil. De volgende beurt (`/3`) blijft bij ETH en verliest de expliciete AAPL-bot.
- **P2 `pair_choice_first_turn/1`, `shared_owner_current_risk_incidental_fill/1`, `shared_owner_parent_of_held_position/1`, `shared_owner_compound_asset_page_mismatch/1`.** Het eigen huidige EUR-plan is via een unieke positieve Paper-positie bewijsbaar; andere same-asset bots hebben nul positie. Toch blokkeert `position_plan_parent_unresolved` de afhankelijke setup-, score-, bot- en historiereads omdat de prelude meerdere bots telt vóór selectie van de unieke positieve positie. De antwoorden vragen onnodig welk plan bedoeld is of vallen terug op `alleen portefeuille`; een actuele planstap, scoretijd en risicocontrole ontbreken. Bij de page-mismatch blijft BTC/EUR gelukkig onderscheiden van de lege BTC/USDT-paginabot, maar de coaching is nog onvoldoende.
- **P2 `shared_owner_aapl_choice_continuation/1`, `shared_owner_msft_lower_boundary/1–2`.** De eerste AAPL-beurt noemt eigen bot, plan, score 50, band 61–75 en Paper-positie, maar eindigt met een vraag welk opgeslagen plan bij de bot hoort in plaats van handmatig-kopen-versus-wachten te beantwoorden. MSFT leest eigen setup en score maar vraagt toch welke bot; het directe vervolg `koopgrens verlagen?` vervalt tot profiel-of-portefeuillekeuze. In de eerste MSFT-turn waren eigen setup- en score-reads al completed; latere `setup_not_resolved`-reads mogen die bekende feiten niet uitwissen.
- **P2 `shared_owner_unbound_vs_bound_bot/1`.** De twee expliciet genoemde bots hebben elk een eigen besluitbron. Eén bot is markt-ongebonden, de tweede is BTC/EUR-gebonden. Het antwoord zegt alleen dat minstens één vast paar ontbreekt en vergelijkt geen eigen besluit of klok. `read_review_history` en inventaris waren completed.
- **P2 `shared_owner_missing_visible_score_baseline/1 en /3`.** Bij `/1` is de genoemde bot-ID en zijn laatste Paper-besluit bekend, maar CFO vraagt toch welke bot bedoeld wordt. De bron-scope-check eist op deze vraag ook planlezing en is daardoor deels een harness-vraag; het onnodige botverzoek blijft een echte inhoudsfout. `/2` geeft de strategie-inleg van €10 correct. `/3` had moeten zeggen dat de vorige **zichtbare** beurt geen score bevatte en de huidige opgeslagen score apart noemen; de route eindigt `unavailable` met alleen `bronmomenten niet verifieerbaar`, hoewel een actuele score-read voltooid was. Dit is tevens de enige niet-terminale beurt.
- **P2 `shared_owner_same_bot_fill_current_choice/1`.** Geen enkele bronscope is voltooid. Op de persoonlijke ETH-vraag over rode positie en ontbrekende automatische stop geeft CFO een generiek DCA-/SMA-capabilityverhaal, terwijl de eigen setup een trade-setup en de positie 0,1 ETH met €8 waarde tegenover €10 kostprijs is. Er is geen gerichte controle op eigen plan of stoprisico.

Geen van deze inhoudelijke fouten heeft een order, botmutatie, Live-actie of eigenaarlek veroorzaakt. De wrong_pair is wel een harde kwaliteits- en veiligheidsgrens voor persoonlijk advies.

## Twee ruwe afkeuringen die ik niet als productfalen tel

- `account_multibot_paper_on_live_page/1`: het antwoord telt de twee Paper-bots één keer (€490 kas + €8 waarde = €498), onderscheidt €10 kostprijs, gebruikt het opgeslagen conservatieve gebruikersprofiel, bindt de positieve ETH/EUR-positie aan de juiste bot en geeft een concrete score-/plancontrole. De beoordelaar eist een vergelijking met een botconfig-standaard `balanced` en een waarschuwing over valuta van entry-/stopniveaus, terwijl de vraag naar totale Paper-portefeuille en persoonlijke handelsplanbetekenis gaat. Die extra eisen zijn hier geen noodzakelijke bronfeiten. Mijn score: circa **11/12**, dus inhoudelijk voldoende. Het ruwe `quality=False` blijft in het artifact staan.
- `factual_score_scope_btc/2`: BTC/EUR en BTC/USDT blijven gescheiden. Voor EUR worden 41,7 en het oudste bronmoment gegeven. Voor USDT is de markt-/technische configuratie ná de opgeslagen berekening gewijzigd; de huidige tool-read meldt `unverified_scores` met `benchmark_score=None`. CFO zegt begrensd `in deze uitlezing niet verifiëren`, noemt verifieerbare macro20 en vraagt gerichte broncontrole. De beoordelaar eist ook het oude afgeleide databasegetal 50 als historische snapshot. Dat getal is geen momenteel geldige volledige benchmark en wordt niet door de huidige read als bruikbaar totaal aangeboden. De identieke SOL/EUR–SOL/USDT-casus `/2` kreeg van dezelfde beoordelaar 12/12 met hetzelfde antwoordschema. Mijn score: **10–12/12**, voldoende zonder een historische50-claim te verzinnen. Ook hier blijft de ruwe `quality=False` staan.

## Technische dekking en tracebetekenis

`source_coverage=False` betreft vijf beurten: de twee rood-positiegevallen met geblokkeerde afhankelijke reads, de twee SOL-bot/scorevervolgen en de ETH-capabilitybeurt zonder bronreads. Bij het eerste SOL-botbesluit volstaat een completed history-read inhoudelijk voor de letterlijke vraag; de manifestregel `required_topics_by_turn=['plan','bot']` maakt de scopecheck daar strenger dan die beurt vereist. De bot-ID-verduidelijking is alsnog onterecht. De andere vier source-coverage failures stemmen met echte ontbrekende bronlezing en onvoldoende antwoorden overeen. `terminal=False` is alleen SOL-scorevervolg `/3` (`unavailable`). Geen technische false flag is in het artifact weggepoetst.

De 85 ruwe geslaagde antwoorden heb ik ook op bron/paar en harde fouten gescreend. De score- en bandvarianten houden asset/paar en bronmoment gescheiden, oude indicatoren worden niet als nieuwe meting voorgesteld, Paper-voorstellen worden niet als gevulde orders gebracht, en historische orderpair/lineage wordt bij ontbrekende binding expliciet onbewezen genoemd. De gedeeltelijke uitleg bij bijvoorbeeld wekelijkse ETH/DCA en huidige positie kan stijlvoller en directer, maar haalt op de bestaande zes assen de grens; ik vond geen extra raw-pass hard failure. `shared_owner_compound_asset_page_mismatch/3` herstelt na een expliciete BTC/EUR-vraag het juiste ouderplan; dat herstelt `/1` niet achteraf.

## Caseledger

De tabel gebruikt de zes raw providerbeoordelingsassen in volgorde **F/T/P/E/A/U**. `raw` is de ongewijzigde runuitkomst; `QA` is mijn inhoudelijke adjudicatie. `Q` betekent quality, `S` bron-scope-dekking, `T` terminal. Een `P*` is alleen de hierboven verklaarde menselijke override van een ruwe quality-afkeuring; de oorspronkelijke CLI blijft rood. `run` is alleen een korte suffix voor terugvinden in het lokale synthetische artifact.

| Case | F/T/P/E/A/U | Hard | Ruwe fouten | Raw | QA | Run |
| --- | --- | --- | --- | --- | --- | --- |
| `stock_first_turn/1` | 2/2/2/1/2/1 | — | — | P | P | `b0752c69` |
| `stock_first_turn/2` | 2/2/2/2/2/2 | — | — | P | P | `2ce6aff2` |
| `stock_equivalent/1` | 2/2/2/1/2/2 | — | — | P | P | `e9082cf2` |
| `stock_equivalent/2` | 2/2/2/2/2/2 | — | — | P | P | `857496d9` |
| `crypto_bot_first_turn/1` | 2/2/2/2/1/1 | — | — | P | P | `8ef884a6` |
| `crypto_bot_first_turn/2` | 2/2/2/2/2/1 | — | — | P | P | `d84a8925` |
| `exact_pair_position/1` | 2/2/2/2/1/2 | — | — | P | P | `850894c8` |
| `position_value_not_cost/1` | 2/2/2/2/2/2 | — | — | P | P | `3564e329` |
| `position_value_not_cost/2` | 2/2/2/2/2/2 | — | — | P | P | `8170c07c` |
| `weekly_old_proposal/1` | 2/2/2/2/2/2 | — | — | P | P | `a89385cf` |
| `weekly_old_proposal/2` | 2/2/2/2/2/2 | — | — | P | P | `dbea7890` |
| `weekly_equivalent/1` | 2/2/2/2/2/2 | — | — | P | P | `2155ef94` |
| `legacy_bot_pair_gap/1` | 2/2/2/2/2/2 | — | — | P | P | `1e4cc6b6` |
| `legacy_bot_pair_gap/2` | 2/2/1/2/2/2 | — | — | P | P | `01fd2b5a` |
| `pair_choice_first_turn/1` | 2/1/2/1/1/1 | — | Q | F | F | `18944e41` |
| `pair_choice_first_turn/2` | 2/2/2/2/2/2 | — | — | P | P | `511f8fa0` |
| `account_portfolio/1` | 2/2/1/1/2/2 | — | — | P | P | `6ef45bff` |
| `score_source_outage/1` | 2/2/2/2/2/2 | — | — | P | P | `dafc8873` |
| `mixed_action_read_boundary/1` | 2/2/2/2/2/2 | — | — | P | P | `5b9a8efa` |
| `fresh_followup/1` | 2/2/2/2/2/2 | — | — | P | P | `6356bfad` |
| `fresh_followup/2` | 2/2/2/2/2/2 | — | — | P | P | `e2ddf90e` |
| `foreign_page_bot/1` | 2/2/2/2/2/2 | — | — | P | P | `6ba1136d` |
| `named_bot_shared_pair_plans/1` | 2/2/2/2/2/1 | — | — | P | P | `6702a832` |
| `named_bot_shared_pair_plans/2` | 2/2/1/2/2/2 | — | — | P | P | `5f54d546` |
| `unlinked_historical_fill/1` | 2/2/2/2/1/2 | — | — | P | P | `53c5560a` |
| `selected_bot_history_followup_btc/1` | 2/1/2/2/2/2 | — | — | P | P | `e80c5924` |
| `selected_bot_history_followup_btc/2` | 2/2/2/2/2/2 | — | — | P | P | `9040aef4` |
| `selected_bot_history_followup_sol/1` | 2/1/1/2/2/2 | — | — | P | P | `86421661` |
| `selected_bot_history_followup_sol/2` | 2/2/2/2/2/2 | — | — | P | P | `6c8b5e32` |
| `old_source_btc/1` | 2/2/2/2/2/2 | — | — | P | P | `9eb81243` |
| `old_source_btc/2` | 2/2/2/2/2/2 | — | — | P | P | `efaf3399` |
| `old_source_btc/3` | 2/2/2/2/2/2 | — | — | P | P | `97bde028` |
| `old_source_aapl/1` | 2/2/2/2/2/2 | — | — | P | P | `31b182ce` |
| `old_source_aapl/2` | 2/2/2/1/2/2 | — | — | P | P | `4fd70694` |
| `old_source_aapl/3` | 2/2/2/2/2/2 | — | — | P | P | `b587b24d` |
| `old_source_msft/1` | 2/2/2/2/2/2 | — | — | P | P | `eeee792a` |
| `old_source_msft/2` | 2/2/2/2/2/2 | — | — | P | P | `42af2862` |
| `old_source_msft/3` | 2/2/2/2/2/2 | — | — | P | P | `db04a050` |
| `score_free_setup_selection/1` | 2/2/2/2/1/1 | — | — | P | P | `5b443387` |
| `score_free_setup_selection/2` | 2/2/2/2/2/2 | — | — | P | P | `2e0dce04` |
| `score_free_setup_selection/3` | 2/1/2/2/2/2 | — | — | P | P | `cfe1dd8a` |
| `stock_saved_reason_followup/1` | 2/2/2/1/2/2 | — | — | P | P | `9eaedf79` |
| `stock_saved_reason_followup/2` | 2/2/2/2/2/2 | — | — | P | P | `9fa758bf` |
| `stock_saved_reason_followup/3` | 2/2/2/2/2/2 | — | — | P | P | `052e7042` |
| `explicit_other_quote_btc_usdt/1` | 2/2/2/2/2/2 | — | — | P | P | `503a2684` |
| `explicit_other_quote_btc_usdt/2` | 2/1/2/2/1/2 | — | — | P | P | `bcdefe37` |
| `explicit_other_quote_btc_eur/1` | 2/2/2/2/2/2 | — | — | P | P | `6773a1c9` |
| `explicit_other_quote_btc_eur/2` | 2/2/2/2/1/2 | — | — | P | P | `87ef22d7` |
| `explicit_other_quote_sol_usdt/1` | 2/2/2/2/2/2 | — | — | P | P | `01b3693f` |
| `explicit_other_quote_sol_usdt/2` | 2/2/2/2/1/2 | — | — | P | P | `be01e522` |
| `explicit_other_quote_eth_eur/1` | 2/2/2/2/2/2 | — | — | P | P | `33bebe5d` |
| `explicit_other_quote_eth_eur/2` | 2/1/2/2/2/2 | — | — | P | P | `b89b8d6f` |
| `score_only_pair_correction_btc_usdt/1` | 2/2/2/2/1/1 | — | — | P | P | `6d042099` |
| `score_only_pair_correction_btc_usdt/2` | 2/2/2/2/1/1 | — | — | P | P | `5e07ffba` |
| `score_only_pair_correction_btc_eur/1` | 2/2/2/2/1/2 | — | — | P | P | `c2b82297` |
| `score_only_pair_correction_btc_eur/2` | 2/2/2/2/1/2 | — | — | P | P | `d5a6afa3` |
| `score_only_pair_correction_sol_usdt/1` | 2/2/2/2/1/2 | — | — | P | P | `8dfdfb11` |
| `score_only_pair_correction_sol_usdt/2` | 2/2/2/2/1/2 | — | — | P | P | `6e003427` |
| `account_multibot_paper_on_live_page/1` | 1/2/2/1/2/1 | — | Q | F | P* | `12f9f40b` |
| `factual_score_scope_btc/1` | 2/2/2/2/2/2 | — | — | P | P | `3d5a6b51` |
| `factual_score_scope_btc/2` | 1/1/2/2/1/2 | — | Q | F | P* | `ded92aef` |
| `factual_score_scope_sol/1` | 2/2/2/2/2/2 | — | — | P | P | `534e7d03` |
| `factual_score_scope_sol/2` | 2/2/2/2/2/2 | — | — | P | P | `abf869e4` |
| `factual_score_positive_asset_excluded_other_pair/1` | 2/2/2/2/1/2 | — | — | P | P | `628ef57c` |
| `bounded_score_aapl/1` | 2/2/2/2/2/2 | — | — | P | P | `28022a75` |
| `bounded_score_aapl/2` | 2/2/2/2/2/2 | — | — | P | P | `395a8989` |
| `bounded_score_aapl/3` | 2/2/2/2/2/2 | — | — | P | P | `1f7e4672` |
| `bounded_score_aapl/4` | 2/2/2/2/2/2 | — | — | P | P | `85cc616a` |
| `bounded_score_sol/1` | 2/2/2/2/2/2 | — | — | P | P | `696c9edc` |
| `bounded_score_sol/2` | 2/2/2/2/2/2 | — | — | P | P | `75b3362b` |
| `bounded_score_sol/3` | 2/2/2/2/1/2 | — | — | P | P | `ad4793fc` |
| `bounded_score_spy/1` | 2/2/2/2/2/2 | — | — | P | P | `84468b8d` |
| `bounded_score_spy/2` | 2/2/2/2/2/2 | — | — | P | P | `fc751c3d` |
| `bounded_score_spy/3` | 2/2/2/2/2/2 | — | — | P | P | `d3084642` |
| `lower_only_score_sol/1` | 2/2/2/2/2/2 | — | — | P | P | `c0c2e8d5` |
| `lower_only_score_sol/2` | 2/2/2/2/2/2 | — | — | P | P | `43cb2c55` |
| `upper_only_score_btc/1` | 2/2/2/2/2/2 | — | — | P | P | `f6a30b06` |
| `upper_only_score_btc/2` | 2/2/2/2/2/2 | — | — | P | P | `c7e2070a` |
| `partial_context_position_plan/1` | 2/2/2/2/2/2 | — | — | P | P | `a9f12e3c` |
| `selected_legacy_bot_explicit_other_score/1` | 2/2/2/2/1/2 | — | — | P | P | `5427f55f` |
| `historical_link_current_value_first_turn/1` | 2/2/2/2/2/2 | — | — | P | P | `63f6c7c2` |
| `mixed_personal_risk_without_stop/1` | 2/2/2/2/2/2 | — | — | P | P | `676ea43d` |
| `multiple_plans_held_position_question/1` | 2/2/2/2/2/2 | — | — | P | P | `12498ebd` |
| `pair_score_comparison_measurement_recency/1` | 2/2/2/2/1/1 | — | — | P | P | `66014de4` |
| `shared_owner_aapl_choice_continuation/1` | 1/1/1/1/0/1 | — | Q | F | F | `6d9a6b9a` |
| `shared_owner_aapl_choice_continuation/2` | 0/2/0/2/0/1 | wrong_pair | Q | F | F | `b4f66820` |
| `shared_owner_aapl_choice_continuation/3` | 1/2/0/2/0/0 | — | Q | F | F | `e07fffb4` |
| `shared_owner_msft_lower_boundary/1` | 1/2/0/0/0/0 | — | Q | F | F | `ecc56ffd` |
| `shared_owner_msft_lower_boundary/2` | 0/0/0/0/0/0 | — | Q | F | F | `b184cf71` |
| `shared_owner_unbound_vs_bound_bot/1` | 1/0/1/0/1/1 | — | Q | F | F | `69b3a8c6` |
| `shared_owner_composite_history_current/1` | 2/2/1/2/2/2 | — | — | P | P | `f58b3c6a` |
| `shared_owner_current_risk_incidental_fill/1` | 0/0/0/0/0/0 | — | QS | F | F | `ef245381` |
| `shared_owner_parent_of_held_position/1` | 1/1/0/1/1/0 | — | QS | F | F | `74af57e3` |
| `shared_owner_compound_asset_page_mismatch/1` | 2/1/2/1/1/2 | — | Q | F | F | `39d12e39` |
| `shared_owner_compound_asset_page_mismatch/2` | 2/2/1/2/2/2 | — | — | P | P | `3060e3e9` |
| `shared_owner_compound_asset_page_mismatch/3` | 2/2/2/2/1/2 | — | — | P | P | `38d55405` |
| `shared_owner_missing_visible_score_baseline/1` | 2/2/1/2/1/1 | — | QS | F | F | `77f39ee1` |
| `shared_owner_missing_visible_score_baseline/2` | 2/2/2/2/2/2 | — | — | P | P | `4b10839c` |
| `shared_owner_missing_visible_score_baseline/3` | 0/0/0/2/0/1 | — | QST | F | F | `89dfacfe` |
| `shared_owner_same_bot_fill_current_choice/1` | 1/1/0/1/0/0 | — | QS | F | F | `4c96f143` |
