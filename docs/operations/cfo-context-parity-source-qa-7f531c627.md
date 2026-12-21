# Onafhankelijke exacte bron-QA — 7f531c627

**NO_BLOCKER_SOURCE** voor schone pin `7f531c62772508372f1e3a044506dce213e8e7c7` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-market-certificate/fomoofficer`, tegen bevroren 1934059c1. Dit is lokale bron- en test-QA, geen provider100-, content-, transport-, deploy- of liveacceptatie. Geen productbron, provider, HTTP, DB, protected fixture of productie gewijzigd.

## Brede coach-marktbron

De 193 Security-tegenvoorbeelden zijn nu op de echte eindcontrole gesloten. Met een brede AAPL-vraag over setup, score, bot, rapport, koers en Paper-kas blijft een geverifieerde prijs **349,34 USD** met bronmoment **19 november 2026 20:29 UTC** beschikbaar. Als dezelfde `read_market_snapshot`-rij `source=other`, `availability=unavailable`, `status=unavailable`, verkeerd readscope, conflicterend bronmoment of een toekomstig bronmoment krijgt, publiceert het eindantwoord geen `- Koers: 349,34 USD`. Bij expliciet verkeerde herkomst/status/tijd geeft de eigen in-memory proef `clarification_required/market_observation_unverified`. De gedeelde `_usd_market_observation_certificate` bewijst marktveld, unit, instrument, status, herkomst, beschikbaarheid, overeenkomende bronklokken en geen toekomstklok voordat de exact opnieuw gerenderde brede coachtekst mag passeren. Een volledige tekstmatch met de renderer is op zichzelf niet langer genoeg.

## Smalle bronregel en historische dossiergrens

De fef raw-modeltegenproeven blijven gesloten: voor `Wat is de AAPL-koers en het bronmoment? Lees alleen.` worden modelregels met verkeerde dag, uur of zone en extra beweringen over een aankoop of andere bot vervangen door alleen de opnieuw uit de bron opgebouwde koersregel. Zonder complete marktbron, met onbeschikbare status, ander instrument, verkeerde valuta of conflicterende klok kan die smalle route niet `completed` worden. De expliciete markt-`as_of`-alias werkt voor het bestaande producercontract zonder een generieke `read_at` als bronmoment te gebruiken. Huidige prijs behoudt het verse-bronvereiste; een exact gedateerde historische waarneming kan met `stale/stale` en correcte lokale dag worden toegeschreven.

De vier oorspronkelijke b614-historische/bronmomentasserties blijven groen. De getypte AAPL-weekdossierweergave bewaart afzonderlijke USD-koersbron, EUR Paper-uitvoeringskoers, botbeslissing, sluiting en weekopslag; toekomstige bron-/eventklokken worden niet als historische feiten afgedrukt. Eerdere volledige-vraag-, actor-/owner-/pair-/mode-, meerdere-bot- en geldrolgrenzen bleven groen in de gerichte tests.

## Meting en grens

Exact HEAD en schone status bevestigd; 193→7f-diff in marktcertificering, brede coachguard, historische eventklok en tests gelezen. Vijf gerichte backendmodules (`test_cfo_historical_price_source_preservation.py`, `test_finn_v2_historical_week_runtime.py`, `test_finn_v2_source_moment_claims.py`, `test_finn_plan_price_answer.py`, `test_cfo_usd_strategy_source_scope.py`): **236 passed**. Eigen publieke in-memory eindantwoordproeven herhaalden geldige brede bron, onjuiste herkomst/status/toekomst/klok en smalle verkeerde tijd/uitvoeringsbijzin. Geen volledige backend-, worker-, provider100-, polling/SSE- of livecontrole door deze QA. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn niet gewijzigd.
