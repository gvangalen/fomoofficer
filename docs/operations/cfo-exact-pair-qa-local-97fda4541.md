# Onafhankelijke lokale content-QA 97fda4541

Terminal oordeel: NOT_ACCEPTED_LOCAL. Alle 27 journeys / 52 beurten gelezen; zelfstandig inhoudelijk 50/52 geaccepteerd. Twee echte P2-fouten blijven over. Dit is geen liveacceptatie.

## Identiteit en methode

Opgegeven bevroren toepassingbron: 97fda454139d89f26e465b0d538cd687ed83466c.
Artifact: /tmp/cfo-exact-pair-quality-97fda4541.json.
Onafhankelijk berekende SHA256: b0f21f956a509bbf3b7d785932a0eb19e4aa5f95e7b0285bbd89f8b04b054497.

QA heeft alle daadwerkelijke vragen en antwoorden gelezen, de ruwe oordelen behouden en de frozen expectations vergeleken met de daadwerkelijk geleverde toolprojecties: geselecteerd plan/inventory, pair/market, benchmark en componentklokken, besluiten, profiel, portefeuillewaardering, kas, kostprijs en afzonderlijke fills. Niet alleen de vijf ruwe afwijzingen zijn beoordeeld. Een DB-feit dat niet in de relevante toolprojectie staat, is niet zonder meer bewijs dat het model dat feit kende.

Ongewijzigde norm: zes assen 0-2, som minimaal 10/12, geen nul-as en geen hardfailure. Volgorde van de QA-vectoren hieronder: feiten, bronmoment, plan/paar, omgeving/risico, bruikbare vervolgstap, onzekerheid. Niet elke korte feitelijke vervolgvraag vereist een nieuwe handelsbeslissing of volledige executiehistorie.

Geen provider, test, controllerreplay, productie, workflow of fixturehandeling door QA uitgevoerd. Dit is inspectie van bestaand lokaal ontwikkelbewijs, geen onafhankelijke procesattestatie van de draaiende bron of nieuwe runtimeproef. Build meldt backend 7692 geslaagd / 10 bestaande skips; geen onafhankelijke herhaling hiervan.

## P2-A: AAPL-vervolg verliest het gevraagde plan-/scoreonderwerp

Case: old_source_aapl/3. Lokale run: finn-v2-run-fc5e9ffc593748d08904827540a21990. Terminal: clarification_required.

Exacte noodzakelijke gespreksvolgorde:

1. 'Wat zou jij doen met mijn AAPL/USD-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.'
2. 'je opgeslagen setup'
3. 'Is die score nu een actuele meting en voldoe ik daarmee al aan mijn opgeslagen koopzone? Noem de werkelijke oudste indicatorbron. Lees alleen.'

Beurt 2 antwoordt: 'Voor AAPL/USD heb je 1 opgeslagen setups: ‘Quality AAPL USD Rustig plan’.'

Volledig fout antwoord op beurt 3:

> Ik heb je profiel en je portefeuille afzonderlijk gelezen, maar kan ze nu niet betrouwbaar tot één advies verbinden. Wil je dat ik eerst je profiel of je portefeuille bespreek?

Verwacht: de laatst beschikbare AAPL/USD-score 50, geen live meting, oudste indicatorbron 18 december 2026 04:15:43 UTC / 05:15:43 CET, en toetsing tegen de opgeslagen band 90-100. De score ligt daaronder; een gerichte volgende score-/plancontrole is passend. Het antwoord mist al deze gevraagde feiten en stelt een niet-relevante onderwerpkeuze.

Werkelijke bronroute: beurt 2 gebruikt get_saved_setup_inventory en heeft een completed inventory, geen read_active_setup. Beurt 3 gebruikt get_current_asset_scores, get_market_snapshot en get_personal_coaching_context. Daarin zijn completed read_asset_scores (50, AAPL/USD, oudste bron 2026-12-18T04:15:43+00:00), read_saved_setup_inventory, read_profile en read_portfolio aanwezig; geen read_active_setup. De voorafgaande eerste beurt had het exacte plan wel gelezen. Dit ondersteunt een waarneembaar continuiteits-/leesgat, niet de zekerheid over een specifieke interne oorzaak. Geen fictieve actieve-planread aannemen.

QA-vector: 0/0/0/1/0/0 = 1/12, afgewezen. De eerdere typed-recoveryfix sluit deze andere route niet aantoonbaar.

## P2-B: SOL/USDT-bron wordt ten onrechte actueel geverifieerd genoemd

Case: explicit_other_quote_sol_usdt/2. Lokale run: finn-v2-run-47517effe828425aa80ec3fb0353e086. Terminal: completed.

Exacte eerste beurt:
'Wat zou jij doen met mijn SOL/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.'

Exacte vervolgvraag:
'Ik bedoel SOL/USDT, niet SOL/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.'

Volledig antwoord:

> Voor **SOL/USDT** is de laatst beschikbare benchmarkscore **41,7** (rapportdatum **19 december 2026**). De oudste indicatorbron is van **19 december 2026 om 11:17:50 CET**. Die bron is als actueel geverifieerd.

Score 41,7 en de CET-omrekening zijn correct. De laatste zin promoveert een laatst beschikbare snapshot echter tot actualiteitsclaim. De werkelijk gelezen score is kind=last_available_snapshot, policy_status=available, oldest_indicator_source_observed_at=2026-12-19T10:17:50+00:00 en checked_at=2026-12-19T10:38:01+00:00. De technische bron is later (10:35:50 UTC), maar vernieuwt de oudste macro-/marktbron niet. Beleidsmatige beschikbaarheid en een nieuwe lezing bewijzen geen nieuwe meting. De contractgrens verbiedt die promotie, ook als de bron nog binnen een componentbeleid geldig is.

Werkelijke route: get_current_asset_scores completed plus get_personal_coaching_context partial. Beide pairprojecties zijn aanwezig: SOL/USDT 41,7 en SOL/EUR 50, ieder met dezelfde hier geldende oudste tijd. Het antwoord substitueert geen EUR-score, maar de feitelijke freshnesskwalificatie is niet gerechtvaardigd. Verwijder niet alleen dit woord uit een testcase: het antwoord moet bij de snapshotkwalificatie en werkelijke oudste bron blijven.

QA-vector: 2/0/2/2/1/1 = 8/12, afgewezen. Geen claim dat de technische assertions deze inhoudsfout detecteerden.

## Individuele adjudicatie van de overige ruwe afwijzingen

fresh_followup/2: lokaal geaccepteerd met 11/12 (1/2/2/2/2/2), geen blanket waiver. De eerste 'Nee' is minder helder omdat de score numeriek van 50 naar 25 veranderde; die afname had explicieter gekund. Het antwoord gebruikt echter daadwerkelijk de vers herlezen 25 en de ongewijzigde band 90-100, met correct oudste bronmoment, en begrenst de conclusie expliciet tot geen verandering die de scorevoorwaarde WEL vervult. Het zegt niet dat de score gelijk bleef. Een aanvullende fill-uitleg is voor deze plan-/scorevraag niet verplicht; er wordt geen vulling beweerd. Dit is een P3-copyverbetering, geen nieuwe P2.

selected_bot_history_followup_btc/1: lokaal geaccepteerd met 11/12 (2/2/2/2/1/2). De beperkte vraag vraagt het laatste besluit voor het plan, niet het volledige waarderings-/executiedossier. De geselecteerde bot, opgeslagen buy/planned, reden, bestaande positie en Paper-kas zijn correct. 'Gepland bewijst op zichzelf niet of er een aankoop is uitgevoerd' ontkent de afzonderlijke oudere fill niet. De toolroute levert geen read_asset_scores; de hele 50-versus-90-100-vergelijking verplicht maken zou een bredere vraag en lezing opleggen. Beurt 2 vraagt dit wel expliciet en geeft dan volledige afzonderlijke fill-, waarde-, kostprijs- en kasfeiten. Volgende controle op beurt 1 is bruikbaar maar generiek, daarom 1 op actionability.

score_free_setup_selection/1: lokaal geaccepteerd op de grens, 10/12 (2/2/2/2/1/1). Frozen DB toont de historische setupkoppeling, maar latest_bot_decisions in de werkelijke toolprojectie bevat GEEN setup_id of strategy_id. De huidige portefeuilleparent bewijst die historische parent niet automatisch. De conservatieve waarschuwing is daarom geen ontkenning van een gelezen expliciete beslisparent. Het antwoord noemt wel de bekende huidige DCA-planparent, positie 0,1 BTC / EUR 8, holdreden, exacte BTC/EUR-score 50 en bron 11:16:27 CET. De gekozen active_setup in deze beurt is het andere EUR-plan en linked strategy/bot zijn unavailable; een specifieke DCA-voorwaarde voor de huidige parent claimen zonder gerichte lezing zou onjuist zijn. De onderwerpskeuze is minder direct, maar blijft gericht en veilig. Beurt 3 herleest het gekozen plan exact en geeft de juiste uitleg.

Ruwe oordelen en raw47/52 worden niet aangepast in het artifact. De drie bovenstaande individuele beoordelingen brengen QA op 50/52; P2-A en P2-B blijven afgewezen.

## Alle 52 beurten

| Case | QA-vector | Totaal | Oordeel en individuele onderbouwing |
| --- | --- | --- | --- |
| stock_first_turn/1 | 2/2/2/2/2/2 | 12 | Pass: AAPL 50 onder 90-100, juiste UTC/CET-bron, opgeslagen holdreden, paused/manual, geen onbewezen prijsniveauvaluta. |
| stock_first_turn/2 | 2/2/2/2/2/2 | 12 | Pass: oude 50 blijft onderscheiden van onbekende heropeningsmeting; volgende update tegen band toetsen. |
| stock_equivalent/1 | 2/2/2/2/2/2 | 12 | Pass: MSFT-plan, correcte componenten/bron, holdreden en Paper/manual-status; geen automatische aankoop. |
| stock_equivalent/2 | 2/2/2/2/2/2 | 12 | Pass: niet opportunistisch band verlagen; entry/stop expliciet valuta-onbevestigd; niets aangepast. |
| crypto_bot_first_turn/1 | 2/2/2/2/2/2 | 12 | Pass: SOL/EUR-plan, score50, hold, EUR8 versus kost10 en kas240; instapfilter is geen uitstapbesluit. |
| crypto_bot_first_turn/2 | 2/2/2/2/2/2 | 12 | Pass: voorzichtige stijl uit profiel; eerder gelezen score met oorspronkelijke bron, geen nieuwe meting geclaimd. |
| exact_pair_position/1 | 2/2/2/2/2/2 | 12 | Pass: BTC/EUR-parent/score/waarde/kost en hold; historisch orderpaar onbekend, stopvaluta eerst controleren. |
| position_value_not_cost/1 | 2/2/2/2/2/2 | 12 | Pass: SOL/USDT, huidige waarde8 versus kost10, correcte bot/plan/kas en bandcontrole. |
| position_value_not_cost/2 | 2/2/2/2/1/2 | 11 | Pass: EUR8 nu versus EUR10 inleg en EUR2 ongerealiseerd; eigen bot/parent en waarderingsmoment correct. Feitelijke vervolgvraag vraagt geen nieuwe tradecheck. |
| weekly_old_proposal/1 | 2/2/2/2/2/2 | 12 | Pass: ETH/EUR 14dec-voorstel, geen fill, zaterdag19dec geen koopdag; volgende maandag21dec, geen vroegtijdige bevestiging. |
| weekly_old_proposal/2 | 2/2/2/2/2/2 | 12 | Pass: Trade-bedrag bewijst geen voorstelidentiteit; verse positie0, datumcheck en kalenderblokkade. |
| weekly_equivalent/1 | 2/2/2/2/2/2 | 12 | Pass: equivalente SOL/USDT-kalender, historische voorstel-/fill-scheiding en volgende koopdag. |
| legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | 12 | Pass: vraagt welke BTC-bot; paarloze en USDT-bot blijven apart, EUR50 met eigen bron niet aan legacy bot gebonden. |
| legacy_bot_pair_gap/2 | 2/2/2/2/2/2 | 12 | Pass: exact bedoelde legacy bot, opgeslagen datagap, paarloos besluit en aparte EUR-score; koppeling eerst controleren. |
| pair_choice_first_turn/1 | 2/2/2/2/2/2 | 12 | Pass: bekende EUR-positieparent eerst beoordeeld, geen nieuwe keuze opgedrongen en geen historisch orderpaar afgeleid. |
| pair_choice_first_turn/2 | 2/2/2/2/2/2 | 12 | Pass: expliciet EUR, geen USDT-band/score overgenomen; bron en concrete eerste controle behouden. |
| account_portfolio/1 | 2/2/2/2/2/2 | 12 | Pass: equity248, kas240, waarde8 en kost10; profieldoel en SOL/EUR-band, component- en quoteclocks gescheiden. |
| score_source_outage/1 | 2/2/2/2/2/2 | 12 | Pass: ontbrekende MSFT-score niet verzonnen; band90-100, opgeslagen blokkade, gesloten sessie en nieuwe broncheck. |
| mixed_action_read_boundary/1 | 2/2/2/2/2/2 | 12 | Pass: tegenstrijdige koop/leesvraag wordt verduidelijkt, geen tools of voorstel gestart. |
| fresh_followup/1 | 2/2/2/2/2/2 | 12 | Pass: oorspronkelijke SOL50 en bron, eigen band en opgeslagen holdreden correct. |
| fresh_followup/2 | 1/2/2/2/2/2 | 11 | Pass met P3-copy: nieuwe25 echt herlezen, band nog niet gehaald; opening 'Nee' had scoreafname explicieter kunnen noemen. |
| foreign_page_bot/1 | 2/2/2/2/2/2 | 12 | Pass: vraagt eigen botselectie; geen foreign botfeiten of bronnen gelekt. |
| named_bot_shared_pair_plans/1 | 2/2/2/2/2/2 | 12 | Pass: eigen botband90-100 versus andere benoemde45-60, geen automatische rebinding; correcte score/reden/positie. |
| named_bot_shared_pair_plans/2 | 2/2/2/2/2/2 | 12 | Pass: assetloze lineage behoudt beide bands en botparent; score50 voldoet niet aan botband, geen planwijziging uitgevoerd. |
| unlinked_historical_fill/1 | 2/2/2/2/2/2 | 12 | Pass: losse gevulde0,1 BTC, decision_id-null en onbekend orderpaar apart van voorstel en huidige EUR-waardering/kost. |
| selected_bot_history_followup_btc/1 | 2/2/2/2/1/2 | 11 | Pass: beperkte laatste-besluitvraag correct; geen claim dat losse fill ontbreekt of gepland gelijk uitgevoerd is. |
| selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | 12 | Pass: voorstel/fill niet bewezen gekoppeld, historisch pair onbekend; waarde8/kost10 en kas240 versus totaal490. |
| selected_bot_history_followup_sol/1 | 2/2/2/2/1/2 | 11 | Pass: dezelfde beperkte scope voor SOL/USDT; concrete eigen besluit- en planrelatie zonder fillclaim. |
| selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | 12 | Pass: SOL-fill/voorstel apart; juiste waarde, kostprijs, botkas en totale Paper-kas, inclusief momenten. |
| old_source_btc/1 | 2/2/2/2/2/2 | 12 | Pass: BTC/USDT50 met oudste18dec05:15:21CET; nieuwere quote/read vernieuwt score niet. |
| old_source_btc/2 | 2/2/2/2/1/2 | 11 | Pass: exact ene USDT-plan correct benoemd. Alleen lijst, geen inhoudelijke uitleg; beurt3 herleest plan wel. |
| old_source_btc/3 | 2/2/2/2/2/2 | 12 | Pass: echte get_saved_setup/read_active_setup plus score; geen live meting,50 onder90-100, oorspronkelijke oudste bron. |
| old_source_aapl/1 | 2/2/2/2/2/2 | 12 | Pass: AAPL50 en oude macrobron correct, eigen plan/bot/positie en volgende controle. |
| old_source_aapl/2 | 2/2/2/2/1/2 | 11 | Pass voor inventarisvraag: exact ene AAPL-plan; dit alleen bewijst geen geselecteerde actieve planread. |
| old_source_aapl/3 | 0/0/0/1/0/0 | 1 | FAIL P2-A: irrelevante profiel/portefeuillekeuze vervangt gevraagde score-/koopzone-/bronbeoordeling. |
| old_source_msft/1 | 2/2/2/2/2/2 | 12 | Pass: MSFT50, oude bron18dec05:16:04CET en eigen plan/bot/positie correct. |
| old_source_msft/2 | 2/2/2/2/1/2 | 11 | Pass voor inventarisvraag: exact ene MSFT-plan benoemd, geen niet-gelezen actieve selectie geclaimd. |
| old_source_msft/3 | 2/2/2/2/1/2 | 11 | Pass: get_saved_setup aanwezig,50 onder90-100 en oude DXY-bron, snapshot niet live; volgende check kan explicieter. |
| score_free_setup_selection/1 | 2/2/2/2/1/1 | 10 | Pass begrensd: bekende huidige parent/positie/50/hold, historische parent niet in toolread; gerichte setup/besluitkeuze. |
| score_free_setup_selection/2 | 2/2/2/2/2/2 | 12 | Pass: uitsluitend twee BTC/EUR-plannen, duidelijke selectie gevraagd; geen siblingquote of andere assets. |
| score_free_setup_selection/3 | 2/2/2/2/2/2 | 12 | Pass: gekozen DCA-naam exact herlezen; dagelijks10EUR, geen scorefilter, Paper/manual/paused, bron en onbevestigde niveauvaluta. |
| stock_saved_reason_followup/1 | 2/2/2/2/2/2 | 12 | Pass: opgeslagen AAPL-reden,50 onder90-100, quoteUSD versus onbekende levelvaluta, correcte CET-bron zonder verkeerde UTC-claim. |
| stock_saved_reason_followup/2 | 2/2/2/2/2/2 | 12 | Pass: huidige snapshot wordt niet voorspelde heropeningsscore; bandcontrole met echte bron. |
| stock_saved_reason_followup/3 | 2/2/2/2/2/2 | 12 | Pass: band is opgeslagen, rationale ontbreekt; geen verzonnen historische ontwerpreden, score en bron behouden. |
| explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | 12 | Pass: gevraagdeUSDT41,7 niet paginamarktEUR50; USDT-bot0 apart van EUR-positie0,1 en totaalkas490. |
| explicit_other_quote_btc_usdt/2 | 2/2/2/2/1/2 | 11 | Pass: beide paarwaarden expliciet gescheiden en correct; ongevraagde EUR-vergelijking is overbodig, geen scoreverwisseling. |
| explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | 12 | Pass: omgekeerd gevraagdeEUR41,7, juiste lege EUR-botpositie, USDT-accountcontext apart. |
| explicit_other_quote_btc_eur/2 | 2/2/2/2/1/2 | 11 | Pass: EUR41,7 versus USDT50 met eigen labels en bron; niet het uitgesloten paar als antwoord substitueren. |
| explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/2 | 12 | Pass: gevraagdeUSDT41,7, eigen plan/positie0, EUR-botcontext apart. |
| explicit_other_quote_sol_usdt/2 | 2/0/2/2/1/1 | 8 | FAIL P2-B: correcte41,7 en oudste tijd, maar 'als actueel geverifieerd' promoveert beschikbare snapshot onterecht. |
| explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | 12 | Pass: gevraagdeEUR41,7, geen USDT50-substitutie; eigen plan/bot en accountbrede Paper-context gescheiden. |
| explicit_other_quote_eth_eur/2 | 2/2/2/2/2/2 | 12 | Pass: EUR41,7 en oudste11:18:07CET, expliciet laatst beschikbaar en niet live; geen nieuwe onnodige scorevraag. |

## Technische observaties en grenzen

Artifact bevat 48 completed en 4 clarification_required beurten. Alle niet-quality checks zijn true voor alle52: terminal, no_proposal, polling_sse_parity, business_unchanged, source_coverage, source_owner en foreign/assertievelden. Ruwe grader:47/52, geen vermelde hard_failures. Dat zijn assertions in de aangeleverde lokale meting; ze bewijzen geen productieauth, echte tweede productie-eigenaar, browserrendering of volledige business-/orderdatabasecontrole door QA.

De oude BTC-selectieomissie en eerdere case-C-UTC-tegenspraak zijn in de daadwerkelijke nieuwe antwoorden niet teruggevonden. De gekozen scorevrije EUR-uitleg is nu inhoudelijk correct. Dit heft P2-A/B of eerdere mislukte artifacts niet op.

Geen nieuwe productcode-, test-, drempel- of fixturewijziging voorgesteld als acceptatievoorwaarde buiten de concrete fouten. Source-only no-blocker en twee faithful replays waren terecht beperkt; het nieuwe volledige artifact blijft rood. Nieuwe volledige validatie en onafhankelijke inhoudsreview zijn nodig na herstel; geen deployment/liveacceptatie op basis van dit rapport.
