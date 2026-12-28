# Onafhankelijke lokale QA — bredere mobiele pagina's

Bron `2f0a724b89f35379ee9aca444fa07f41e92c856a`, webexport `http://127.0.0.1:8088`, uitsluitend geïsoleerde lokale API `http://127.0.0.1:18001` en bestaande disposable lokale QA-accounts. Geen productieaccount, businessmutatie of mockresponse. Verlopen lokale sessies zijn opnieuw via normale login vernieuwd; alleen tijdelijke tokenbestanden in `/tmp` zijn aangepast.

## Resultaat

**Scoped PASS voor algemene breedte en navigatielayout op 320 en 390 px.** Geen zichtbare horizontale paginaoverflow of blocking card-in-card marge in de geteste schermen. Desktopkleuren en typografische hiërarchie zijn behouden. De fysieke native build en Live-brokerholdings vallen buiten deze lokale browsermeting.

| Scherm | 320/390 px | Waarneming |
| --- | --- | --- |
| Portfolio | PASS | Buitenruimte circa 12 px; extra frame- en paginapadding weg. Doelkaart benut beschikbare breedte; Live/Paper-keuze en actieknoppen blijven zichtbaar. |
| Analyse | PASS | Assetkaart, watchlist en filters passen; 320 px filters lopen naar volgende regel zonder paginaoverflow. |
| Bots | PASS | Kop, tabs en filterrij passen; inhoudskaarten behouden leesbare marge. |
| Plan en Strategieën | PASS | Kop, advies-/stappenkaart en strategiekaarten passen zonder buitenoverflow. |
| Rapporten | PASS | Kop en donkere CFO-kaart blijven binnen de buitenrand. |
| Profiel | PASS | Accountkaart en taalinstelling binnen 320 px. |
| Admin | PASS | Vier tabs AI, Telemetrie, Gebruikers en Systeemlogs behouden leesbare kaarten en waar nodig regelomloop. |
| CFO | PASS | Gedeelde buitenrand en chatinvoer passen. |

Voor de vijf hoofdtabs, drie secundaire pagina's en alle vier admin-tabs is in Chromium op beide breedtes `document.documentElement.scrollWidth == document.body.scrollWidth == window.innerWidth` gemeten (320 respectievelijk 390 px). Dit bewijst geen lange inhoud buiten de eerste viewport; screenshots tonen de zichtbare paginaopbouw.

De nieuwe 44 px `Werkwijze`-schakelaar is bereikbaar: op Portfolio 320 px is de eerste stap aanvankelijk afwezig, na openen zichtbaar, en na sluiten weer afwezig. Na Analyse→Portfolio bleef de open toestand bestaan; de gebruiker kan nog steeds sluiten. Geen verlies van stappeninhoud.

## Niet positief bewezen

- De disposable lokale account heeft geen Live-brokerholdings. De nieuwe drie kolommen met lange aantallen/waardes konden daarom niet met echte rijen worden getest. Broncode gebruikt nu flexibele kolommen in plaats van een geforceerde 320 px brede horizontale tabel; dit blijft een native/echte-data visuele check.
- Native safe-area-insets en fysiek toestel zijn niet met deze webexport gevalideerd.
- Diepere inhoud na scrollen en elke mogelijke tekstlengte/vertaling zijn niet exhaustief bekeken.

## Bewijs

- `/tmp/mobileqa-wide-320-portfolio.png`, `/tmp/mobileqa-wide-390-portfolio.png`
- `/tmp/mobileqa-wide-{320,390}-{watchlist,setup,automation,cfo,reports,strategies,profile}.png`
- `/tmp/mobileqa-wide-{320,390}-admin-{ai,telemetry,users,logs}.png`
- `/tmp/mobileqa-wide-bounds.cjs` (read-only meet- en disclosureproef)
