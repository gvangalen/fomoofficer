# Onafhankelijke exacte bron-QA — b5357051b

**SOURCE_BLOCKED** voor schone pin `b5357051b53d1e6434605b3d7fe43715fcaa65e9` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-claim-actor-proof/fomoofficer`, tegen bevroren eb56. Dit is een read-only publieke in-memory bronreview, geen provider/HTTP/DB/protected/productie- of liveacceptatie; geen bronbestanden gewijzigd.

## P2 blocker: claim-ID heeft nog gewone ongeparseerde vormen

De vorige eb56-fout voor een **correcte AAPL-vraag** met een antwoord over een andere bot/setup/strategie is slechts voor enkele ID-schrijfwijzen gesloten. In `backend/services/finn_v2_responses_answer_verifier.py`, `_usd_strategy_base_claim_supported` rond regels 2408 en 2450, herkennen de nieuwe patronen `bot 999`, `setup #999` en `setup ID 999`, maar missen koppelteken/“nummer”/dubbelepunt. Met dezelfde publiek synthetische bron (`read_active_setup` AAPL/USD, gekoppelde eigen USD-strategie `base_amount=10`, Paper-bot 7953, complete inventory) en vraag `Wat is het opgeslagen basisbedrag van mijn AAPL-strategie? Lees alleen.` leveren vier foutieve modelantwoorden elk **`completed` en ongewijzigde tekst**:

- `De basisinleg van bot-ID 999 is $10.`
- `De basisinleg van botnummer 999 is $10.`
- `De basisinleg van setup ID: 999 is $10.`
- `De basisinleg van strategie-ID 999 is $10.`

Geen van die actor-ID’s wordt door de huidige eigenaarbron bewezen. De USD-basis $10 wordt dus weer aan een niet-bestaande/andere actor toegeschreven. Dit is dezelfde claim-side actorfamilie als de eb56 Security P2, niet een algemene vraag om een universele taalparser. Verwacht: deze gewone ID-notaties aan dezelfde opgeslagen setup/strategie/bot-tuple binden of fail-closed verduidelijken. De gebruiker mag met de correcte vraag geen raw completed antwoord met bot/setup/strategie 999 krijgen.

Dezelfde publieke probe toont ook dat een vrij geformuleerde **antwoordnaam** nog kan worden geleend: `De basisinleg van plan Ander AAPL plan is $10.`, `De basisinleg van strategie Verkeerde Strategie is $10.` en `De basisinleg van de andere AAPL-strategie is $10.` eindigen eveneens `completed`. De bestaande naamcontrole zoekt alleen geciteerde namen of namen die al letterlijk in de broninventory staan; een nieuwe ongeciteerde foutnaam valt daarbuiten. Dit bevestigt dat uitbreiding met nog enkele ID- of naamsynoniemen de volledige claimfamilie niet sluit. Een brongetypeerde canonieke antwoordprojectie of gerichte verduidelijking voor niet-geattesteerde modelclaims is nodig.

## Wel gesloten / behouden grenzen

De eerder exact gemeten eb56-varianten (`Ander AAPL plan`, `strategie #999`, `setup #999`, `bot 999`, `Live-bot 7953`) worden nu geweigerd. Geldige eigen AAPL/USD-strategie en Paper-bot 7953 met USD-basis $10 blijven antwoordbaar; geldig geciteerd setup/strategienaam blijft mogelijk. Verkeerde BTC-vraag/AAPL-USD-bron, gemengde EUR-positiewaarde €8 plus USD-koers $80, bewezen afzonderlijke USD-raming, geplande-besluit/ontbrekende-stopcorrecties, twee eigen bots en terugkeer naar held BTC/EUR ouderplan zijn in de relevante bestaande tests behouden. De interne `saved_strategy_current_readback` wordt alleen na fresh source renderer/turncontroles gecertificeerd; deze blocker betreft juist de raw modeltekst die vóór die uitzondering completed kan blijven.

## Uitvoering en limiet

Exact HEAD en schone status bevestigd; eb56→b535 productdiff en Security-eb56-hoofdgevallen gelezen. Drie gerichte modules (`test_cfo_usd_strategy_source_scope.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`) **52 passed**. Vier extra publieke in-memory negatieve ID-varianten en drie vrije naamsvarianten hierboven reproduceerden de blocker; `live bot` en verkeerd geciteerd plan werden wel afgewezen. Geen provider-, HTTP-, DB-, productie- of protected runs. De oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn in deze delta niet gewijzigd.
