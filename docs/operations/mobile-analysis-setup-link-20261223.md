# Analyse → gekoppelde setup — 23 december 2026

Een tik op de setupstatus in de Analyse-watchlist selecteerde alleen de asset. De status is nu een aparte toegankelijke knop die de eerste backend-gerangschikte setup binnen dezelfde markt opent in de bestaande editor van Mijn Plan. De marktkeuze-sheet sluit eerst. De route-ID wordt na openen verbruikt, zodat sluiten en opnieuw openen werken. Dit voert niets uit en slaat niets op.

Exacte marktresponses moeten overeenkomen met symbol, koersvaluta en market_id. De symbol-only route filtert exact-paarsetups weg. Ontbrekende/onbeschikbare primaire matches leveren een foutmelding op; er wordt geen andere setup geraden. Late responses na vertrek of marktwijziging worden genegeerd.

Validatie:

- Mobile typecheck geslaagd; 127 tests geslaagd, inclusief vier gerichte tests voor ranking, ontbrekende IDs, legacy versus exactpaar en verkeerde marktscope.
- Expo lint: 0 errors, 78 warnings; geen lintwaiver.
- Onafhankelijke gerichte bron-QA: eerdere modal/paarselectieproblemen gesloten, geen resterende materiële bronblocker.
- Android lokale standalone Release-build geslaagd (26s). Navigatie gemeten vanuit de inline watchlist én marktkeuze-sheet op393dp, dezelfde eigen opgeslagen setup geladen. Editor sluiten en heropenen op320dp geslaagd; chip198×44dp en volledige tekst zichtbaar. Geen save, order of botactie uitgevoerd.
- De native proef gebruikte een uitsluitend lokale HTTP-fixture die de gereedstatus simuleert boven echte eigenaargebonden backendrecords. Dit bewijst de klikroute/editor, niet actuele financiële benchmarkvoorwaarden. Tijdelijke native localhostconfig is hersteld; niets daarvan is onderdeel van de productdiff.

Niet uitgerold of op de fysieke iPhone geïnstalleerd. Geen backend/frontend/opswijzigingen, productieaccountacties of brede CFO-acceptatie. De afzonderlijke Mijn Plan/benchmark-tegenstrijdigheid uit de mobiele hertest is niet door deze navigatiefix opgelost.

## Aanvullende kaartindeling

De actieve setup bovenaan Mijn Plan gebruikt nu dezelfde `savedPlanGroup`-kaart als de plannenlijst: oppervlaktekleur, zichtbare rand, 16px-hoeken en 12px-binnenruimte. Setup, gekoppelde strategie en risico/uitvoering blijven samen in één buitenkaart; geen extra binnenkaarten of gewijzigde acties. Dit is een aparte presentatiewijziging, niet onderdeel van de eerdere native navigatieproef.
