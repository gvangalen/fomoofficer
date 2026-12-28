# Onafhankelijke exacte bron-QA — 11ddd3c60

**SOURCE_BLOCKED** voor schone pin `11ddd3c6003d0d891af75de66dc5b5bf82f22ed5` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-money-role/fomoofficer`, tegen bevroren ec38. Publieke in-memory proeven en aanwezige tests, geen productbron/provider/HTTP/DB/protected fixture/productie gewijzigd. Geen provider-, content- of liveacceptatie.

## P2: samengestelde vraag kan gedeeltelijk als volledig eindigen

Met bestaande publieke `_trace()` en `_answer()` uit `test_cfo_usd_strategy_source_scope.py`, zonder optionele `read_portfolio`-rijen, bevat de eigen AAPL-bron een marktkoers **$80** én een afzonderlijk opgeslagen USD-strategiebasisbedrag **$10**. Vraag: `Wat is de AAPL/USD-koers en mijn basisbedrag? Lees alleen.` Modelantwoord: `De AAPL/USD-koers is $80.` Eindresultaat: **`completed`, ongewijzigd**. Het gevraagde basisbedrag ontbreekt. De nieuwe `_current_usd_quote_source_read` grijpt terecht niet in omdat de vraag niet uitsluitend naar de koers vraagt, maar `_minimal_read_answer`/de bestaande eindcontrole houdt de gedeeltelijke modeltekst wel als volledig antwoord. Dit schendt expliciet de gevraagde extra-topicgrens. Het antwoord moet beide bewezen feiten geven of gericht aangeven welk onderdeel nog ontbreekt; `completed` voor alleen de koers is onjuist.

## P2: gedateerde koersvraag gebruikt bron van andere dag zonder afbakening

Dezelfde trace bevat alleen een marktprijs met bronmoment **20 december 2026 11:36:16 UTC**. Vraag: `Wat was de AAPL/USD-koers op 18 december 2026? Lees alleen.` Modelantwoord: `De AAPL/USD-koers is $80.` Eindresultaat: **`completed`, ongewijzigd**, hoewel de enige aangehaalde prijsbron twee dagen later ligt. De strikte canonieke actuele-koersroute grijpt terecht niet in, maar de USD-prijscertificering bewijst slechts bedrag/valuta/instrument en niet het gevraagde historische tijdvenster. Een actuele quote mag geen koers op 18 december certificeren. Dezelfde bronvraag voor 19 december eindigt ook `completed`. Dit is een bron/tijd-P2 in de expliciet gevraagde historische grens.

## Positieve en negatieve herproeven

De ec38-fout is voor de exacte enkelvoudige huidige koersvraag gesloten: met vraag `Wat is de AAPL/USD-koers? Lees alleen.` en bronkoers $80 wordt raw `AAPL/USD staat op $10.` vervangen door canoniek `De AAPL/USD-koers is $80.` met `completed`. Dezelfde geldige $80-bron werkt voor `staat op`, `noteert`, `handelt op` en `=`, ongeacht modelbedrag. Zonder bron of met conflicterend/ongeldig marktveld kan de canonieke route geen volledig antwoord maken. Blote USD-tokens zonder positieve bronrol vallen niet meer terug op globale numerieke dekking door strategy.base_amount. Eerdere geldige €25-basis plus US$346,61-prijs in dezelfde komma/`en`-zin, b535 canonieke basis-actornegatieven, 78a verkeerde prijs, levelvaluta, asset/pair/bronmoment en gemengde EUR/USD-vormen blijven in de gerichte tests groen.

## Meting en beperking

Exact HEAD en schone status bevestigd; ec38→11ddd-diff in verifier/finalizer/tests gelezen. Vier gerichte backendmodules (`test_cfo_usd_strategy_source_scope.py`, `test_finn_plan_price_answer.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`): **129 passed**. Twee eigen gebruikerszichtbare eindantwoordtegenproeven hierboven blijven rood. Geen volledig backend-, worker-, provider100-, polling/SSE- of livecontrole. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn niet gewijzigd.
