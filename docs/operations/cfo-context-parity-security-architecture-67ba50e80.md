# Security en structurele bronreview — 67ba50e8001553d4ccbc6cbce6993e6a33d32138

**Oordeel: NOT CLEARED (scoped source-time P2).** Read-only review van de schone delta tegenover 5c8f71a6c1feaa55c2dcf3cea884af867fc8d6c2 en relevante geërfde grenzen. Geen productbestanden gewijzigd en geen provider-, HTTP-, DB-, productie- of beschermde QA-run gedaan. Dit is geen runtime- of live-acceptatie.

## Gemeten blocker: accountminimum als klok van geselecteerde botwaarde

`_paper_bot_valuation_certificate` in `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py` retourneert bij een beschikbare accountwaardering `data.valuation_as_of` als klok voor de geselecteerde botwaarde. De typed coachtekst noemt dat `Waarderingsbronmoment voor deze positiewaarde`. De echte producent `portfolio_overview_service.py` berekent account-`valuation_as_of` als het minimum van de prijsbronnen van **alle gehouden bots**. Daardoor kan de genoemde klok van een andere bot komen, hoewel bedrag en actor juist zijn.

Eigen volledige `_minimal_read_answer`-proef op de publieke AAPL3-call fixture: behoud geselecteerde AAPL-bot 12714 met 0,1 AAPL, €8 waarde, €10 kost, eigen `price_as_of=06:24:41Z` en `fx_as_of=06:26:41Z`. Geef de bestaande BTC-sibling coherent een gehouden positie 0,1/€5/€5 met `price_as_of=04:00Z`, en pas in alle drie reads de accounttotalen naar waarde13/equity753/invested15 en `valuation_as_of=04:00Z` aan. Het resultaat is `completed` met juiste AAPL €8, maar de zin `Waarderingsbronmoment voor deze positiewaarde: 05:00 CET.` De AAPL-eigen vroegste prijs/FX-bron is 07:24:41 CET. Accountminimum mag bij accounttotalen staan; voor een botgebonden waarde moet de klok uit de bot-eigen geattesteerde prijs/FX-rol komen. Dit is same-owner tijdprovenance, geen eigenaarlek of bedragverwisseling.

## Eerder blocker en geërfde controles

- De 5c8-statuscontradictie is gesloten: alle drie completed AAPL-portfolioreads met `valuation_available=True` maar account en/of bot `valuation_status='unavailable'` geven geen €8-waarderingsclaim. Legacy ontbrekende status bij positief booleanbewijs blijft toegestaan. Een andere ongetaxeerde gehouden bot kan accounttotalen onbeschikbaar maken terwijl een expliciet geselecteerde AAPL-bot zijn eigen aantoonbare waarde behoudt; de nieuwe certificaattak eist dan `missing_price`-status, geen accounttotaal, eigen `price_as_of` en indien nodig `fx_as_of`.
- Eigen eerdere omkering €8/€10, account-uitleestijd als waarderingsklok, verzonnen klok en extra tegenstrijdige modelzin blijven niet in het voltooide antwoord; de current-positiebody wordt opnieuw uit de eigenaarbron opgebouwd. De nieuwe onjuiste klok ontstaat in die bronprojectie zelf.
- Botrisico en gebruikersvoorkeur blijven afzonderlijke owner-readrollen; geen geschiktheidsrang of ontbrekende botinstelling wordt ingevuld. Het assetloze stijlvervolg vraagt vorige voltooide onmiddellijke eigenaar/conversatie-subjectidentiteit plus huidig setup-ID/naam en verse bronnen. Historische besluit-FK is event-entiteit; geen bewijs van oude regelversie, fill-koppeling of orderpaar. Ruwe owner/pair/market/mode/conflict- en actiegrenzen zijn in de delta niet verruimd.

## Eigen validatie en limiet

`pytest -q --disable-warnings` op `test_cfo_provider100_risk_lineage_position.py` en `test_cfo_provider100_multicall_projection.py`: **42 passed**. Daarnaast de volledige in-memory AAPL status-, rol-, foutklok- en twee-held-botklokproeven hierboven. De door Build gemelde 466 focused/2483 CFO/3637 runtime resultaten zijn niet door mij uitgevoerd. Full backend, worker, provider100 en onafhankelijke inhouds-QA blijven afzonderlijke gates op een nieuwe bronpin.
