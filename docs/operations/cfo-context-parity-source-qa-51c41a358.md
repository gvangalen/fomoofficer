# Onafhankelijke bron-QA — 51c41a358e5a8c824f75c1734e385de9e1a6708e

**Verdict: NO_BLOCKER_SOURCE binnen deze bronreview.** Read-only lokale bronanalyse en bestaande publieke synthetische tests. Geen provider, HTTP, DB, productie of beschermde QA; geen runtime- of live-acceptatieclaim.

## Identiteit en scope

De worktree was schoon op de opgegeven SHA, opvolger van bevroren be49cef9b252264adbc6825cdb0aea246075077f. De productdelta is beperkt tot de exacte-paar-parenthelper en één ReadExecutor-vlag voor een planleestarget. Het originele 100-case-matrix-JSON, de graderunner en de 19 acceptatieasserties verschillen niet van de vorige pin; de clientrelease blijft buiten deze backenddelta.

## Bronleestarget tegenover positieclaim

De ReadExecutor roept `position_plan_inventory_target(..., read_subject_only=True)` alleen aan wanneer de actuele gebruikersvraag als complete positie-/planvraag is herkend, de gebruiker exact één handelspaar noemt en de server de genoemde asset en pair aan die vraag heeft gebonden. Hij leest eerst de actuele assetidentiteit, een complete eigen setupinventaris gefilterd op dat paar en de Paper-portefeuille. Daarna selecteert hij hoogstens één bot waarvan bot-, strategie- en setup-ID's via de opgeslagen parent-/childgrafiek en instrumentidentiteit overeenkomen. Model- of paginapaar alleen geeft geen leestarget.

`read_subject_only=True` laat voor het *lezen van het plan* een onbekende of nul hoeveelheid toe, maar wijzigt de hoeveelheid of waardering niet. De gewone, impliciete parentselectie en de antwoordgrenzen voor een **aangehouden** positie blijven een positieve eindige hoeveelheid eisen. De feitelijke Paper-bot-tekst zegt bij onbekende hoeveelheid dat de positie niet verifieerbaar is; de account-held-renderers gebruiken eveneens aparte positieve-hoeveelheidscontroles. Het huidige exacte-paarantwoord claimt bij onbekende hoeveelheid geen open positie.

## Tegenstrijdige of ambigue bronnen

De direct tegenstrijdige portfolio-identiteit `symbol=BTC/USDT` samen met `pair=BTC/EUR` wordt niet als BTC/EUR-parent geaccepteerd. De volledige inventaris, exacte quote- en marketidentiteit, unieke geldige bot-ID's, volledige meerbotdekking, één bewezen parent, Paper-modus en niet-negatieve eindige hoeveelheid of onbekende hoeveelheid zijn vereist. Twee plausibele parents, verkeerde siblingquote, negatieve hoeveelheid, Live of een ontbrekende gebruikerspaarbinding vallen terug op `unresolved` en starten geen afhankelijke setup-/strategy-/botreads. Een pairloze portefeuille mag alleen via een onafhankelijk bewezen eigen inventaris-/instrumentgrafiek als huidige planbron dienen; dat bewijst geen historisch orderpaar of bezit.

## Metingen en begrenzing

- Acht relevante testbestanden: **197 geslaagd**, inclusief de onveranderde oorspronkelijke exacte-USDT-helpertest.
- Nieuwe echte ReadExecutor-proeven met `position_qty=None` en `0`: beide binden setup77/strategy12/bot31 als planleestarget, zonder de bronhoeveelheid te wijzigen; fout portfolio-instrument en alleen model-/paginapaar blijven `unresolved` zonder afhankelijke reads.
- Bestaande bot+cash, same-event-conflict, impliciete held-parent, multi-bot- en pairgrenzen bleven groen.
- Dit is geen bewijs dat iedere natuurlijke expliciete-paarzin via deze executor loopt. De aparte bestaande pair-coachroute blijft bestaan; in een eerdere publieke FrontDoor-proef claimde die bij onbekende hoeveelheid geen open positie. Geen full backend, provider100, CI of beschermde live QA is in deze review uitgevoerd.
