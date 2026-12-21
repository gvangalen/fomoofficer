# Onafhankelijke bron-QA — 18ff785681cfa005b5747eadaa6ec8d2918daff4

**NO_BLOCKER_SOURCE (lokaal, beperkt tot bron en publieke synthetische regressies).** Worktree `cfo-provider100-three-contracts/fomoofficer` stond schoon op de genoemde SHA. Dit is geen herhaalde provider100-proef, productie-QA of liveacceptatie. De eerdere 7f-run bleef NOT_ACCEPTED_LOCAL100; de vier foutfamilies zijn hier op bronniveau beoordeeld.

## Metingen

- Diff vanaf `7f531c62772508372f1e3a044506dce213e8e7c7`: vier backenddiensten, drie nieuwe testmodules en vier publieke synthetische bronfixtures. Geen wijziging in de oorspronkelijke 54 journeys/100 vragen, rubric, runner, 19 asserties of clienttrees.
- Eigen gerichte pytest: `test_finn_v2_historical_week_runtime.py`, `test_finn_v2_source_moment_claims.py`, `test_finn_plan_price_answer.py` en de drie nieuwe CFO-contractmodules: **111 geslaagd**, exit 0. De kleinere nieuwe contractset alleen: **11 geslaagd**, exit 0. Bestaande Pydantic-deprecatiewaarschuwingen blijven zichtbaar.
- Geen HTTP, database, provider, worker, beschermde fixture of productiestatus aangeraakt. Geen code of tests gewijzigd.

## Beoordeling van de vier eerdere foutfamilies

1. **MSFT/USD-prijsclausule:** een ongefundeerde vrije USD-instap wordt niet overgenomen. De finalizer berekent het eigen plan/score/bot/portfolioantwoord opnieuw uit dezelfde complete brontrace en voert opnieuw de gewone checks uit. De publieke positieve test behoudt MSFT/USD, band 90–100, score 50, hold en EUR-waarden; de onjuiste `$100` verdwijnt. Zonder eigenaargebonden parent blijft de uitkomst niet completed.
2. **Geselecteerde bot → plan:** `get_decision_history` bindt eerst de door de eigenaar geverifieerde open bot en vraagt vervolgens actuele parent-, strategie-, score- en botstatusbronnen. De actuele EUR-parent wint van een USDT-paginasuggestie. De marker geeft alleen actoridentiteit; finalizer eist verse, onderling gelijke bot/setup/strategy-ID's. Incomplete parentbronnen worden niet completed. De publieke FrontDoor→echte ReadExecutor→finalizer-test toont BTC/EUR, band en score.
3. **Ongebonden legacy-bot en twee bots:** de renderer bewaart de bewezen parentband apart van het niet-bewezen handelspaar. Mijn eerste voorlopige vermoeden dat de nieuwe `saved_parent`-tak onbereikbaar was, was onjuist: na het bewaren wordt `setup` bij een ongebonden of afwijkend paar expliciet op `None` gezet. De legacytest toont band 90–100 maar bindt de losse EUR-score niet aan de bot. Een voltooide vergelijking van twee eigen botbesluiten houdt hun redenen, Paperomgeving en afzonderlijke paarstatus zichtbaar; er wordt geen order of EUR-score als botfeit verzonnen.
4. **ETH/EUR-contextwissel:** een onmiddellijke, alleen lezen vervolgvraag met expliciet nieuw paar erft uitsluitend het vraagtype van de vorige eigen voltooide beurt. Nieuwe ownerreads gebruiken ETH/EUR, niet de BTC/USDT-pagina. De integratietest door de ReadExecutor eindigt completed met ETH/EUR en zonder BTC- of siblingbotfeiten.

## Grenzen en resterende risico's

- De nieuwe contextwisselherkenning is bewust begrensd tot formuleringen als `En hoe zit dat met ETH/EUR? Lees alleen.` en een directe, eigenaargebonden vorige coachbeurt. Andere natuurlijke formuleringen zijn niet met een nieuwe providerproef bewezen.
- De tests leveren synthetische voltooide bronrijen; zij bewijzen de controllerketen en guards, niet de kwaliteit van een echt modelantwoord of de productiebronbeschikbaarheid. De 100 providerbeurten moeten op exact deze pin opnieuw onafhankelijk worden beoordeeld voordat een inhoudelijke acceptatieclaim mogelijk is.
- Geen aangetroffen bronblokker in deze scope. De oorspronkelijke 7f-prijs-, tijd-, actor- en actiongrenzen bleven groen in de uitgevoerde historische/source-moment/plan-price regressies; een volledige backendgate behoort aan de aparte Build-validatie.
