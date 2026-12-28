# Onafhankelijke exacte bron-QA — eb56f7444

**NO_BLOCKER_SOURCE** voor schone pin `eb56f744467cdc0d917f32add36be23dc1ebe78f` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-strategy-owner-proof/fomoofficer`, tegen bevroren 1025-basis. Read-only bronreview en publieke in-memory tests; geen provider, HTTP, DB, protected fixture, productie of productbron gewijzigd. Dit is geen inhoudelijke provider- of liveacceptatie.

## Beoordeelde actorbinding

De 1025 USD-geldrolcontrole accepteerde een `$10`-basisbedrag uit een eigen AAPL/USD-strategie zelfs wanneer de vraag de **BTC-strategie** bedoelde. In eb56 bindt de claim nu aan de gevraagde asset/paar en exact `read_active_setup` → `read_linked_strategy`-ID, valuta en bedrag; aanwezige complete ownerinventory moet dezelfde parent en child ondersteunen. Benoemde setup/strategie/bot en Paper/Live-modus worden apart vergeleken. De nieuwe smalle bewaker in `_minimal_read_answer` geldt ook voor een kort rauw `completed` antwoord vóór de algemene amountverifier. De uitzondering `trusted_strategy_readback` is beperkt tot een opnieuw uit de bronnen gerenderde configuratie na de bestaande prijs-/bron-/turncontroles; de onjuiste modeltekst krijgt die reden niet.

Exacte publieke negatieve proeven met dezelfde AAPL-bron geven `clarification_required/saved_base_amount_subject_unverified` voor BTC-vraag, Live-bot 7953, AAPL/EUR-vraag, onbekend bot-ID 999 en anders benoemd AAPL-plan. Een extra eigen probe met twee AAPL-setups en een ongespecificeerde AAPL-strategievraag eindigt fail-closed in `current_owner_sources_conflict`, niet in een willekeurige siblingkeuze. Een verkeerde strategie-asset, tegenstrijdige inventory-child-valuta of -basisbedrag en afwezige portefeuille bij een verkeerde asset komen niet als rauw `$10`-antwoord door.

Geldige positieve gevallen blijven werken: exacte eigen AAPL-strategie en Paper-bot 7953 met USD-basis $10, ook als de optionele portefeuille-read ontbreekt; een andere-eigenaarclaim wordt daarvoor niet toegelaten. Gemengde officiële EUR-positiewaarde €8 plus AAPL/USD-koers $80, aparte bewezen USD-raming en de 1025 BTC/ETH geplande-besluit/ontbrekende-stopcorrecties zijn in de relevante testmodules ongewijzigd groen. Assetloze “mijn strategie” zonder voldoende referent wordt gericht verduidelijkt; een exact genoemde Paper-bot blijft antwoordbaar.

## Uitvoering en grenzen

- Exacte HEAD en schone status bevestigd; 1025→eb56 diff van verifier, finalizer, tests en status gelezen.
- Gerichte modules: `test_cfo_usd_strategy_source_scope.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`: **44 passed**. Extra eigen publieke in-memory proeven voor asset/mode/pair, ontbrekende portefeuille, twee AAPL-setups en assetloos onderwerp uitgevoerd.
- De oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn in deze delta niet gewijzigd. Geen volledig backend-/worker-/provider100-/live-oordeel door deze review.

Resterende grens: deze bewaker is een specifieke USD-basisbedrag/actorcontrole; hij bewijst geen universele semantische dekking van alle mogelijke geldzinnen. Ik vond binnen de gevraagde concrete bronroute geen reproduceerbare releaseblocker.
