# Architecture review — af9ffa81e3cabad95af995394df9f61d2826b5e8

## Scope en basis

Read-only review van de schone commit `af9ffa81e3cabad95af995394df9f61d2826b5e8` tegenover `7889e8b2620280d0ce0d4840db72d7b11cd13565` in `cfo-inventory-projection-coherence`. Ik las de gewijzigde services, de relevante regressietests en de producer van inventarislezingen. Ik wijzigde geen productcode en deed geen gedeelde runtime-, database-, provider- of productieproef. De door Build gemelde tests zijn niet mijn meting.

## Oordeel: NOT CLEARED

De nieuwe `_inventory_projection_conflicts` sluit de eerdere grens waarbij een volledige inventaris een tegenstrijdige smallere inventaris kon negeren. Hij controleert nu zowel aanwezigheid als afwezigheid van setup-ID's in overlappende complete lezingen, en weigert een actuele conflicterende parentgrafiek. Dat is de juiste bestaande leesgrens: een eerdere parentcertificering maakt tegenstrijdige huidige brondata niet geldig.

**Blocker — legitieme timeframe-subset wordt als bronconflict aangemerkt.** `FinnV2ToolExecutionService.read_saved_setup_inventory` normaliseert de gevraagde timeframe naar hoofdletters en filtert rijen met `str(row.get('timeframe')).upper()` (`finn_v2_tool_execution_service.py:715,731-732`). De adapter geeft de opgeslagen timeframe ongewijzigd terug (`finn_v2_tool_adapters/setup_inventory_tool_adapter.py:54`). De nieuwe projectie vergelijkt echter `row['timeframe'] == timeframe_filter` zonder dezelfde normalisatie, zowel bij controle van een subset zelf als bij projectie van een dekkende collectie (`finn_v2_guided_read_scope.py:1226-1241`). Een opgeslagen `4h` wordt dus terecht geleverd voor filter `4H`, maar daarna onterecht als `membership`-conflict afgekeurd. Een pure lokale aanroep met dezelfde globale rij en een complete subset met filter `4H` retourneert `{'membership'}`. Dit kan een correct planantwoord vervangen door een bronconflict of keuzevraag. De nieuwe regressies testen een werkelijk tegenstrijdige `4H`-subset, maar niet deze producergetrouwe case.

## Overige grenzen

- De nieuwe eigenaarbrede Paper-portefeuillelezing bij `get_active_plan_and_strategy` levert een actuele parentgrafiek voor dezelfde bestaande toolaanroep. Zij verruimt geen schrijf- of handelsbevoegdheid.
- Expliciet genoemd handelspaar en impliciet asset-only verzoek blijven verschillend: een quote-gefilterde inventaris mag alleen voor de expliciete paarvraag volstaan. Dat voorkomt dat een EUR-plan als uniek voor heel BTC wordt behandeld.
- De vaste-bedrag- en scorebronwoordkeuzes zijn alleen guards op reeds gelezen feiten. Zij berekenen geen nieuw handelsbesluit en rechtvaardigen geen actuele score uit een oude bronmeting.
- Ik vond in deze delta geen tweede adviesbrein, nieuwe service, opslagcontract of actiepad. Dit is een broncoherentie- en UX-correctheidsblocker, geen aangetoonde authenticatie- of uitvoeringsfout. QA moet na broncorrectie het gedrag onafhankelijk beoordelen.

## Gerichte vervolgstap

Gebruik bij inventarislidmaatschap en projectie exact dezelfde timeframe-equivalentie als bij de producer, bijvoorbeeld canoniek `.upper()` voor niet-lege timeframewaarden. Houd afwijkende echte timeframes en tegenstrijdige ID's afgekeurd. Voeg een regressie toe met opgeslagen `4h`, filter `4H`, dezelfde setup-ID en dezelfde complete inhoud; behoud de negatieve test met een werkelijk ontbrekende of vreemde setup-ID. Daarna zijn nieuwe source review en de gewone releasegates nodig; deze review is geen runtimeacceptatie.
