# Onafhankelijke bron-QA — b2e21bbd93d113a390f44ac3ead3ec16787ca8bf

**Verdict: SOURCE_BLOCKED.** Alleen read-only lokale bronanalyse; geen provider, HTTP, DB, productie of beschermde QA. Geen live-acceptatieclaim.

## Identiteit en scope

De worktree was schoon. Backend tree `c088d38278e8b23590b56be491434ae0cbf7182b`, frontend tree `4dbbca1134af8ae542fb08b784929ea3400dfec5`, mobile tree `0242d70b948a5658bac47c6291493ed949a83281`. Het originele matrix-JSON en de runner verschillen niet van pin `514329a9cb9d2835c5624bc651249e2b584fdf98`.

## Blokker P2 — uitgesloten bot toch in leesbinding

Bij een vraag met één positieve bot en een expliciet uitgesloten andere bot gebruikt `positive_bot_ids()` terecht alleen de positieve ID, maar `FinnResponsesFrontDoor._bind_bot_decision_evidence()` berekent `explicit_bot_ids` met een ruwe regex over *alle* botnummers. De twee-ID-tak wist vervolgens de enkelvoudige modelselectie en zet `_latest_bot_decision_ids` op beide nummers. Ook de vroege antwoordtak in `finn_v2_run_service.py` gebruikt ruwe IDs. Hierdoor kan de uitgesloten bot toch worden gelezen, in de vergelijking terechtkomen en een onnodige relationele verduidelijking uitlokken. Dit schendt de gekozen actor, al is er geen bewijs van een vreemde eigenaar of uitvoeractie.

Lokale publieke synthetische reproductie:

`Vergelijk bot 11115, niet bot 11117: wat was het laatste besluit van bot 11115? Lees alleen.`

- `positive_bot_ids(question)` → `[11115]`
- `_bind_bot_decision_evidence(...).inputs` → `{'_latest_bot_decision_ids': [11115, 11117], '_latest_bot_decisions_only': True}`

Relevante bron: `backend/services/finn_v2_responses_front_door.py` rond regels 2723–2755 en `backend/services/finn_v2_run_service.py` rond 2191. De owner-bound ID-selectie in `finn_v2_tool_execution_service.py` gebruikt zelf al `positive_bot_ids`, maar de eerdere frontend-binding en finalizer liggen niet op hetzelfde contract.

## Overige beoordeelde grenzen

- Unieke gehouden Paper-bot wordt alleen gekozen na volledige botportefeuillescope, positieve eindige hoeveelheid, unieke geldige bot-ID's en passend setup/strategy/pair-parent. Zero-position siblings worden niet als tweede parent geteld. Expliciet ander handelspaar mag die parent niet lenen.
- Voor stock/ETF zonder uitgesproken paar is de partial subject gebonden aan één catalogquote, één volledige eigen setupinventaris-parent en exacte setup-ID/naam/paar/market-overeenkomst. De gedeeltelijke identiteit draagt geen scoreautoriteit; vervolg leest actuele bronnen opnieuw.
- Twee positieve bot-ID's blijven als afzonderlijke eigen actors in de read-executor. De adapter onderscheidt een ontbrekende beslissing van een onbekend paar. De vroege source-only antwoordtak controleert actorconsistentie, owner-source-conflicten en gemengde vraagonderwerpen voordat zij een besluitantwoord voltooit.
- Zichtbare vorige basisinleg kan alleen als voortzettingsonderwerp dienen na direct voorafgaande voltooide eigenaarbeurt, identiek setup/strategy-parent en zichtbaar bedrag in dezelfde pairclausule. Een scorevergelijking vraagt verse scorebron en beweert geen oude score als niet zichtbaar geverifieerd.
- De tests van de geïntegreerde branch dekken de eerdere AAPL/ETH drift, unieke gehouden bot met zero sibling, twee bots, single-bot-history met incidentele fill, gemengde cashvraag, tegenstrijdige bron en partiële score-uitval.

Deze statische/gerichte meting kan de inhoud van de nieuwe volledige providerproef niet beoordelen. De uitsluitingsfout moet eerst op een nieuwe schone pin worden gecorrigeerd en opnieuw onafhankelijk beoordeeld.

## Uitgevoerde metingen

- Drie nieuwe testbestanden: **45 geslaagd**.
- Bestaande parity-controller, gedeelde eigenaar-matrix en quality-matrix tests: **37 geslaagd**.
- Eigen publieke synthetische exclu­sie-reproductie: **fout bevestigd**.
