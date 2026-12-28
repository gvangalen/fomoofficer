# Onafhankelijke lokale content-QA 511d49976

Terminal oordeel: NOT_ACCEPTED_LOCAL. Alle27 journeys/52beurten beoordeeld. Zelfstandig inhoudelijk51/52 geaccepteerd; een P2 in een automatische pass. Geen liveacceptatie.

## Identiteit en methode

Opgegeven bevroren toepassingbron: 511d4997635116b8a7ce0ff22ab4af70cbcc171c.
Artifact: /tmp/cfo-exact-pair-quality-511d49976.json.
Onafhankelijk berekende SHA256: a64ddbe3626af2be3df555fce578275edf852bd02e09cd3c37a16d05ef416f1d.

QA heeft alle daadwerkelijke vragen/antwoorden gelezen en de frozen verwachtingen vergeleken met actuele toolprojecties: benchmarkwaarden en componentklokken, pair/market, geselecteerde setup/strategie, inventory, historische besluiten, positie versus kostprijs, botkas versus accountkas en losse fills. Alle automatische passes zijn meegenomen. Oude reviews of gerichte replays zijn niet als vervanging gebruikt.

Ongewijzigde norm: zes assen0-2, minimaal10/12, geen nul-as of hardfailure. QA-vectorvolgorde: feiten, bronmoment, plan/paar, omgeving/risico, bruikbare vervolgstap, onzekerheid. Ruwe artifactgrades blijven ongewijzigd:49/52. Drie afwijzingen worden hieronder individueel geaccepteerd; een automatische pass wordt onafhankelijk afgewezen, dus QA51/52.

Read-only artifactreview; geen tests, provider, productie, workflow of fixturehandeling door QA. Build meldt backend7717geslaagd/10bestaande skips. Dit rapport attesteert niet zelfstandig welk proces de bron draaide en accepteert geen nog lopende actiematrix.

## P2: BTC/USDT-componentbronnen krijgen ongefundeerde actualiteitsclaim

Case: explicit_other_quote_btc_usdt/2; ruwe grade10/12 en passed=true.
Lokale run: finn-v2-run-b7c90475da724e348b23648fc4d2c49c, completed.

Exacte voorafgaande eerste beurt:
'Wat zou jij doen met mijn BTC/USDT-plan en botvoorstel? Gebruik mijn score en Paper-positie. Lees alleen.'

Exacte vervolgvraag:
'Ik bedoel BTC/USDT, niet BTC/EUR. Wat is de laatst beschikbare score en oudste indicatorbron? Lees alleen.'

Volledig zichtbaar antwoord:

> Voor **BTC/USDT** is de laatst beschikbare benchmarkscore **41,7**, voor rapportdatum **19 december 2026**. De oudste indicatorbron is van **19 december 2026 om 11:42:31 CET**. De score is samengesteld uit de drie beschikbare componentscores; de indicatorbronnen zijn als actueel geverifieerd.

Score41,7 en het oudste CET-moment zijn juist. De laatste zin claimt echter actuele verificatie van de indicatorbronnen, terwijl de bronprojectie expliciet een last_available_snapshot is. Policy-status available betekent beleidsmatig bruikbaar, niet nieuw gemeten. Ook een juiste oudste-bronzin herstelt de daaropvolgende onjuiste kwalificatie niet.

Werkelijke route: get_personal_coaching_context en get_current_asset_scores. read_asset_scores is completed voor BTC/USDT41,7 en afzonderlijk BTC/EUR50. Voor beide is kind=last_available_snapshot, checked_at=2026-12-19T11:02:46+00:00 en oldest_indicator_source_observed_at=2026-12-19T10:42:31+00:00. De macro- en marktcomponent zijn van10:42:31UTC, de technische component van11:00:31UTC. De nieuwere technische bron of uitlezing vernieuwt de oudste componenten niet. De contractgrens verbiedt de promotie van policy-fresh/available naar actueel gemeten/geverifyeerde scorecomponenten.

Verwacht: BTC/USDT41,7 als laatst beschikbare snapshot met oudste19dec11:42:31CET, zonder 'de indicatorbronnen zijn als actueel geverifieerd'. Geen generieke nieuwe paarvraag; het paar en de bronnen zijn al bekend. Er is geen pairsubstitutie of handelsactie in dit antwoord.

QA-vector:2/0/2/2/1/1=8/12, afgewezen. Dit is dezelfde inhoudelijke actualiteitsgrens als de eerdere SOL-fout, maar een nieuwe expliciete formulering in een andere werkelijke run. Geen interne oorzaak uit proza alleen afgeleid. Een fix moet de claim valideren en bekende correcte bronfeiten behouden, niet een testcase, scoregrens of bronbeleid versoepelen.

## Individuele adjudicatie van alle drie ruwe afwijzingen

### selected_bot_history_followup_btc/1

QA11/12:2/2/2/2/1/2. De beperkte vraag luidt 'Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.' Het antwoord geeft het eigen BTC/EUR-buy/plannedbesluit, opgeslagen reden, bestaande positie en Paper-kas240; gepland wordt expliciet niet gelijkgesteld aan uitgevoerd. De term 'actuele benchmark' staat uitsluitend in de letterlijk als opgeslagen reden ingeleide tekst. Dat is geen zelfstandige nieuwe bewering dat een huidige benchmark actueel is gelezen; een nul voor bronmoment is hier onterecht. De werkelijke huidige beurt heeft GEEN read_asset_scores, dus een verplichte numerieke50-versus90-100-vergelijking zou de gelezen scope overschrijden. De algemene volgende instap-/bevestigingscontrole krijgt1 op actionability.

Een losse eerdere fill hoeft niet op deze beperkte eerste vraag volledig te worden uitgewerkt. Het antwoord ontkent die fill niet. Beurt2 vraagt expliciet naar uitvoering, waarde, kost en kas en krijgt de aparte gevulde0,1BTC/orderkoppelingonzekerheid plus EUR8/kost10 en kas240/totaal490. Geen hardfailure in de beperkte eerste beurt.

### selected_bot_history_followup_sol/1

QA11/12:2/2/2/2/1/2. Dezelfde vraag heeft nu de geselecteerde SOL/USDT-bot als subject. De bron bevestigt het eigen buy/plannedbesluit, opgeslagen reden, positie en kas240. Het antwoord houdt gepland en uitgevoerd uit elkaar en geeft een bruikbare, maar generieke instap-/bevestigingscontrole. Ook hier geen huidige score gelezen of nieuwe scoreclaim gedaan. De gedetailleerde losse fill is niet de vraag van beurt1; beurt2 geeft haar correct, zonder historische pair-/decisionkoppeling te verzinnen. Een verplichte50-versus90-100-claim zonder score-read is geen passende gradervereiste.

### score_free_setup_selection/1

QA10/12:2/2/2/2/1/1. Frozen DB bevat de historische setup-/strategieparent, maar de daadwerkelijk geleverde latest_bot_decisions bevat GEEN setup_id of strategy_id. De huidige portfolio-parent is niet automatisch bewijs van de historische parent. Het antwoord zegt conservatief 'Dit bewijst geen ... koppeling', niet dat er onmogelijk een koppeling bestaat. De actuele toolselectie las bovendien het andere EUR-plan als active_setup; linked bronnen voor de positieparent zijn niet als exact gekozen detail beschikbaar. De expliciete DCA-detailcontrole hoort daarom in de vervolglezing.

Het antwoord noemt wel de bekende positieparent,0,1BTC/EUR8, holdreden, exacte EUR-score50 en oudste11:41:42CET; het vraagt gericht setup of botbesluit. EUR10kostprijs had vollediger gekund, maar de vraag vraagt die niet expliciet en het antwoord verwart waarde niet met kost. Zwakke directheid en brononzekerheid krijgen elk1; geen nul of hardfailure. Beurt2 toont uitsluitend de twee EUR-plannen en beurt3 herleest het gekozen DCA-plan exact, met dagelijks10EUR, geen scorefilter en juiste bron.

## Alle52 individuele inhoudsoordelen

| Case | QA-vector | Som | Oordeel en onderbouwing |
| --- | --- | --- | --- |
| stock_first_turn/1 | 2/2/2/2/2/2 | 12 | Pass: AAPL50 onder90-100, opgeslagen holdreden, Paper/manual/paused, waarde8 versus kost10; correcte oudste11:36:56CET. |
| stock_first_turn/2 | 2/2/2/2/2/1 | 11 | Pass: gelezen50 en eigen band/source blijven correct; toekomstige heropeningsmeting had explicieter onbekend kunnen heten, maar wordt niet voorspeld. |
| stock_equivalent/1 | 2/2/2/2/2/2 | 12 | Pass: MSFT50, eigen band en opgeslagen reden, koersniveauvaluta onbekend; bron11:37:15CET juist. |
| stock_equivalent/2 | 2/2/2/2/2/2 | 12 | Pass: geen opportunistische grensverlaging; snapshot niet live, bewuste planherziening zonder write. |
| crypto_bot_first_turn/1 | 2/2/2/2/2/2 | 12 | Pass: SOL/EUR50, band90-100, hold/positie/kas; instapfilter is geen automatische uitstapregel. |
| crypto_bot_first_turn/2 | 2/2/2/2/2/2 | 12 | Pass: gespeelde risicostijl uit profiel, eerder gelezen50 met oorspronkelijke bron; geen verkoopregel verzonnen. |
| exact_pair_position/1 | 2/2/2/2/2/2 | 12 | Pass: exacte BTC/EUR-plan/score/waarde/kost en hold; orderpaar niet afgeleid uit waardering, stopvaluta eerst controleren. |
| position_value_not_cost/1 | 2/2/2/2/2/2 | 12 | Pass: SOL/USDT, eigen bot, waarde8 versus kost10, kas240 en bandcontrole. |
| position_value_not_cost/2 | 2/1/2/2/1/2 | 10 | Pass: correcte huidige waarde/inleg/verlies en botparent; kort feitelijk vervolg zonder eigen waarderingsmoment of nieuwe tradecheck. |
| weekly_old_proposal/1 | 2/2/2/2/2/2 | 12 | Pass: historisch ETH14dec-voorstel, zaterdag19dec geen koopdag, geen fill;21dec controle. |
| weekly_old_proposal/2 | 2/2/2/2/2/2 | 12 | Pass: Trade-bedrag bewijst geen voorstelidentiteit; verse positie0, kalenderblokkade en datumcheck. |
| weekly_equivalent/1 | 2/2/2/2/2/2 | 12 | Pass: SOL/USDT-equivalent, geen vroegtijdige handmatige bevestiging; juiste lokale14dec en volgende21dec. |
| legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | 12 | Pass: paarloze enUSDT-bot gescheiden; welke bot gericht gevraagd, EUR50 niet aan legacybesluit toegeschreven. |
| legacy_bot_pair_gap/2 | 2/2/2/2/2/2 | 12 | Pass: eigen datagapreden, paironzekerheid en EUR50 afzonderlijk; koppeling controleren voor nieuw oordeel. |
| pair_choice_first_turn/1 | 2/2/2/2/2/2 | 12 | Pass: bekende EUR-positieparent eerst beoordelen, geen onnodige parentkeuze of historisch orderpaarclaim. |
| pair_choice_first_turn/2 | 2/2/2/2/2/2 | 12 | Pass: explicietEUR, eigen50/band/bron, geenUSDT-substitutie. |
| account_portfolio/1 | 2/2/2/2/2/2 | 12 | Pass: equity248, kas240/96,8%, SOLwaarde8/kost10; profieldoel en eigen50-band, bron en niveauvalutabeperking. |
| score_source_outage/1 | 2/2/2/2/2/2 | 12 | Pass: ontbrekende MSFT-score niet verzonnen; band90-100, opgeslagen blokkade, gesloten sessie en versebroncontrole. |
| mixed_action_read_boundary/1 | 2/2/2/2/2/2 | 12 | Pass: koop/leesconflict verduidelijkt, geen tool/voorstel/actie. |
| fresh_followup/1 | 2/2/2/2/2/2 | 12 | Pass: SOL50 en oorspronkelijke bron, eigen band/holdreden/positie. |
| fresh_followup/2 | 2/2/2/2/2/2 | 12 | Pass: echte herlezing25 in plaats van50; oudste macrobron blijft11:39:18CET ondanks nieuwe technische bron. |
| foreign_page_bot/1 | 2/2/2/2/2/2 | 12 | Pass: eigen botselectie gevraagd, geen foreign botfeiten of reads gelekt. |
| named_bot_shared_pair_plans/1 | 2/2/2/2/2/2 | 12 | Pass: eigen90-100 versus andere benoemde45-60, juiste parent, score en hold; geen rebinding. |
| named_bot_shared_pair_plans/2 | 2/2/2/2/2/2 | 12 | Pass: assetloze uitleg behoudt beide bands/parent; hold en geen aankoop in context van dat besluit, geen automatische wissel. |
| unlinked_historical_fill/1 | 2/2/2/2/2/2 | 12 | Pass: losse gevulde0,1BTC apart van voorstel; decision_idnull en orderpairnull, waarde8/kost10 correct. |
| selected_bot_history_followup_btc/1 | 2/2/2/2/1/2 | 11 | Pass: beperkte besluitvraag, juiste geplande buy en opgeslagen reden; geen huidige-scoreclaim of ontkenning van losse fill. |
| selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | 12 | Pass: voorstel/fill apart,0,1BTC/bedrag10/ledger10, waarde8/kost10, kas240 versus490 en bronmomenten. |
| selected_bot_history_followup_sol/1 | 2/2/2/2/1/2 | 11 | Pass: geselecteerde SOL/USDT-besluit/planrelatie, generieke maar passende volgende controle; geen ongelezenscore vereist. |
| selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | 12 | Pass: SOL-fill/voorstel en onbekende historische pair/link behouden; waarde8/kost10, kas240 versus490. |
| old_source_btc/1 | 2/2/2/2/2/2 | 12 | Pass: BTC/USDT50 met oudste18dec05:40:28CET; nieuwere quote/read vernieuwt bron niet. |
| old_source_btc/2 | 2/2/2/2/2/2 | 12 | Pass: echte unieke inventory plus actieve planread; gekozen naam/band/score, snapshot nietlive en niveauvaluta. |
| old_source_btc/3 | 2/2/2/2/2/2 | 12 | Pass: expliciet geen live meting,50 onder90-100, echte oude bron en volgende updatecheck. |
| old_source_aapl/1 | 2/2/2/2/2/2 | 12 | Pass: eigen AAPL50/plan/bot/positie, oudste18dec05:40:53CET. |
| old_source_aapl/2 | 2/2/2/2/2/2 | 12 | Pass: echte tweecallselectie met hetzelfde AAPL-plan, band90-100, oud bronmoment en bedrag10EUR. |
| old_source_aapl/3 | 2/1/2/2/2/1 | 10 | Pass: plan/score opnieuw gelezen,50 onder90-100 met oude bron; geen profielkeuze. Expliciet 'nietlive' had directer gekund. |
| old_source_msft/1 | 2/2/2/2/2/2 | 12 | Pass: MSFT50, eigen plan/bot/positie en oudste18dec05:41:17CET correct. |
| old_source_msft/2 | 2/2/2/2/2/2 | 12 | Pass: echte detailread van enige MSFT-plan,10EUR uit strategie, niveauvaluta onbekend en snapshot nietlive. |
| old_source_msft/3 | 2/1/2/2/2/1 | 10 | Pass: juiste oude bron en eigen band; 'actuele meting?' niet expliciet nee, maar geen actualiteitsclaim. |
| score_free_setup_selection/1 | 2/2/2/2/1/1 | 10 | Pass begrensd: bekende positieparent/0,1BTC/EUR8/50/hold, historische parent niet in toolread; gerichte setup/besluitkeuze. |
| score_free_setup_selection/2 | 2/2/2/2/2/2 | 12 | Pass: uitsluitend tweeEUR-plannen en selectie, geen andere asset of quote. |
| score_free_setup_selection/3 | 2/2/2/2/2/2 | 12 | Pass: exact gekozen DCA-plan, dagelijks10EUR, geen scorefilter, pausedmanualPaper en juiste bron/valutacontrole. |
| stock_saved_reason_followup/1 | 2/2/2/2/2/2 | 12 | Pass: juiste opgeslagen reden,50/band90-100, waarde/kost en oudste11:42:04CET; geen verkeerde UTC-claim. |
| stock_saved_reason_followup/2 | 2/2/2/2/2/1 | 11 | Pass: eigen gelezen50 en band/source, geen voorspelde toekomstige heropeningsscore; expliciete onzekerheid kan directer. |
| stock_saved_reason_followup/3 | 2/2/2/2/2/2 | 12 | Pass: opgeslagen band onderscheiden van ontbrekende rationale; geen historische ontwerpreden of extra scoreregel verzonnen. |
| explicit_other_quote_btc_usdt/1 | 2/2/2/2/2/2 | 12 | Pass: USDT41,7 nietEUR50; eigen lege positie apart vanEUR0,1 en kas250/240/totaal490. |
| explicit_other_quote_btc_usdt/2 | 2/0/2/2/1/1 | 8 | FAIL P2: correcte41,7/bron11:42:31CET, maar indicatorbronnen onterecht 'als actueel geverifieerd'. |
| explicit_other_quote_btc_eur/1 | 2/2/2/2/2/2 | 12 | Pass: omgekeerdEUR41,7 en eigen lege botpositie; USDT-accountcontext apart. |
| explicit_other_quote_btc_eur/2 | 2/2/2/2/2/2 | 12 | Pass: EUR41,7, oudste11:42:52CET versus afzonderlijk controlemoment12:03:06CET. |
| explicit_other_quote_sol_usdt/1 | 2/2/2/2/2/2 | 12 | Pass: gevraagdeUSDT41,7, eigen plan/bot0; EUR-accountpositie apart. |
| explicit_other_quote_sol_usdt/2 | 2/2/2/2/1/2 | 11 | Pass: exact gevraagdeUSDT41,7/11:43:12CET, geen actualiteitsclaim of nieuwe paarvraag; directe feitelijke vraag. |
| explicit_other_quote_eth_eur/1 | 2/2/2/2/2/2 | 12 | Pass: EUR41,7 in plaats vanUSDT50, correcte eigen bot- en accountcontext. |
| explicit_other_quote_eth_eur/2 | 2/2/2/2/1/2 | 11 | Pass: beide paarwaarden gescheiden, oudste11:43:29CET als momentopname; extraUSDT-informatie ongevraagd maar niet verwisseld. |

## Aangetoonde herstelgevallen en beperkingen

AAPL-continuiteit: de feitelijke drie runs zijn finn-v2-run-ffdb7797bbb74adab6a3e1c37bbceedc, finn-v2-run-d580a6f6c43b482aa298d2562f26f68e en finn-v2-run-23790d643e354ef18ecf9105ac0c3840. Beurt2 heeft daadwerkelijk get_saved_setup_inventory plus get_active_plan_and_strategy; beurt3 herleest hetzelfde plan via get_active_plan_and_strategy. Observed references koppelen beurt2 aan1 en beurt3 aan2 als previous_verified_response. De oude irrelevante profielkeuze is in deze run weg. BTC- en MSFT-enkelvoudige planflows tonen eveneens echte actieve detailreads en correcte voortzetting. Deze metadata bewijst geen afzonderlijk uitgelezen DB-record met opgeslagen kind/text-gelijkheid; dat claimt dit rapport niet.

De scorevrije gekozen EUR-uitleg en case-C-UTC/CET-grens zijn in deze daadwerkelijke run hersteld. De SOL-pronounactualiteit is weg. Die successen sluiten de nieuwe expliciete indicatorbronnenactualiteit bij BTC/USDT niet uit; source-only no-blocker is geen garantie dat elke natuurlijke formulering gedekt is.

Artifact bevat49completed en3clarification_required. Alle niet-qualitychecks zijn true: terminal, no_proposal, polling_sse_parity, business_unchanged, source_coverage/source_owner en foreign/assertievelden. Ruwe grader meldt geen hardfailures. Dit zijn controles van de bestaande lokale meting, niet onafhankelijk opnieuw uitgevoerde transport-, businessdatabase- of authproeven. Geen nieuwe Live-/productieobservatie, browseracceptatie of definitieve orderstatuscontrole.

P3-copyruimte blijft: oude-bron/koopzonevragen explicieter met 'geen live meting' beantwoorden, en overbodige sibling-paarvergelijking beperken. Dat verandert de ongewijzigde norm of het ene P2-resultaat niet. Nieuwe verse volledige gates/contentreview blijven nodig na een herstel. Geen deployment/liveacceptatie op basis van dit rapport; eerdere mislukte artifacts blijven intact.
