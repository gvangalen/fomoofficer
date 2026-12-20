# Onafhankelijke bron-QA — d283fea7146f48db50c9b232ff6dedb697e6e75c

**Verdict: SOURCE_BLOCKED (P2).** Read-only bronreview met publieke synthetische in-memory proeven en bestaande tests. Geen provider, HTTP, DB, productie of beschermde QA; geen live-acceptatieclaim.

## Identiteit

De worktree was schoon op de opgegeven SHA. De delta ten opzichte van b2e21bbd93d113a390f44ac3ead3ec16787ca8bf raakt zes backendservicebestanden, één regressietestbestand en documentatie. Het originele 100-case-matrix-JSON, de graderunner en de 19 acceptatieasserties zijn in deze delta ongewijzigd. De frontend/mobile-code is niet in deze backendfix gewijzigd.

## Hersteld in bron: expliciet uitgesloten bot

`positive_bot_ids()` voedt nu binder, executor, gedeeltelijke feitenrenderer en vroege finalizer. Een oude private `_latest_bot_decision_ids` wordt in de enkelvoudige actorroute verwijderd. Lokale binderproef voor `Wat was het laatste besluit van bot 11115, niet bot 11117? Lees alleen.` geeft alleen `{asset: BTC, bot_id: 11115, _latest_bot_decisions_only: true}`. De nieuwe regression bouwt ook een trace met de uitgesloten bot en verifieert dat de eindtekst alleen de gevraagde bot noemt. De twee echt positief genoemde bots blijven in de twee-ID-route.

Voor een uitsluitend feitelijke vraag `Wat was het laatste besluit van bot 11130? Lees alleen.` laat de executor de model-/paginahint BTC niet meer als geschiedenisfilter gelden. In-memory eigenaaradapter geeft dan het eigen SOL/EUR-besluit terug; zonder bestaande bot geeft hij geen verzonnen beslissing. Een historisch venster houdt beide positief gevraagde actoren apart. Unknown/foreign bot kan geen opgeslagen ouderplan verkrijgen via een andere bot; ongebonden paar blijft ongebonden.

## Nieuwe P2-blokker: gemengde vraag hangt nog aan model-/paginahint

De single-actor-correctie in `finn_v2_tool_execution_service.py` en `review_tool_adapter.py` geldt alleen wanneer `_latest_bot_decisions_only` waar is. Bij een read-only vraag die naast het botbesluit ook cash vraagt, staat deze vlag niet aan:

`Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen.`

Met een modelselectie `get_decision_history({asset: BTC})` op een BTC-pagina maakt FrontDoor `{asset: BTC, bot_id: 11130}` en voegt `read_portfolio` toe. De executor houdt `asset=BTC`. De adapter filtert de eigen, expliciet genoemde SOL/EUR-bot via `decision_asset=BTC` weg. In een volledig lokale eigenaar-Repository-proef met bot11130 SOL/EUR hold gaf `ReviewToolAdapter.execute(user_id=7, asset='BTC', selector={bot_id:11130, asset:'BTC'})` **nul** `latest_bot_decisions`; dezelfde eigen bron met `asset=None` gaf **één** SOL-besluit. Daardoor ontbreekt het gevraagde botfeit vóór de finalizer; die mag het besluit niet verzinnen. De bestaande mixed-question-test controleert terecht dat de vroege bot-only terugweg geen cashantwoord overslaat, maar bewijst niet dat het botbesluit werkelijk wordt gelezen.

Relevante locaties: `backend/services/finn_v2_responses_front_door.py` rond 2715–2760; `backend/services/finn_v2_tool_execution_service.py` rond 827–901; `backend/services/finn_v2_tool_adapters/review_tool_adapter.py` rond 537–568. Een eventuele correctie moet de expliciete eigenaar-bot-ID voor de historyread onafhankelijk van model-/paginahints binden, ook bij gemengde read-only vragen, en de afzonderlijke cashbron blijven lezen. Een door de gebruiker zelf geschreven tegenstrijdig asset/paar moet afzonderlijk worden beoordeeld. Geen bron-/testwijzigingen gedaan.

## Overige beoordeelde grenzen en checks

De voorafgaande unieke gehouden Paper-parent, partiële stock/ETF-identiteit, scorevervolg en multi-botvergelijking bleven in de relevante suite groen. De actorselectie is eigenaargebonden in de repository; er is geen bewijs voor vreemde-eigenaarlek of uitvoeractie in de gemeten fout. Dit verdict beoordeelt bron en synthetische regressies, niet de inhoud van een nieuwe 100-case-providerproef.

- Nieuwe actor-, stock- en unique-held-bestanden plus bestaande parity/matrixbestanden: **83 tests geslaagd**.
- Eigen binderproeven: uitgesloten bot → één positieve ID; alleen feitelijke named bot → één ID; twee positieve bots → twee-ID-pad.
- Eigen pure adapterproef: gemengde route met asset BTC verwijdert eigen SOL-besluit, terwijl asset=None het besluit levert.
