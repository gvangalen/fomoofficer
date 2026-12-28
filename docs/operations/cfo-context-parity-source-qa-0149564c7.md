# Onafhankelijke bron-QA — 0149564c73794d8073b93ee798eb3dfecd7863f6

**Verdict: NO_BLOCKER_SOURCE binnen deze bronreview.** Read-only lokale bronanalyse en bestaande publieke synthetische tests. Geen provider, HTTP, DB, productie of beschermde QA; geen runtime- of live-acceptatieclaim.

## Identiteit en scope

De worktree was schoon op de opgegeven SHA, opvolger van bevroren 51c41a358e5a8c824f75c1734e385de9e1a6708e. De productdelta is beperkt tot de actorselectie vóór het exacte-paar-parentbewijs. Het originele 100-case-matrix-JSON, de graderunner en de 19 acceptatieasserties verschillen niet van de vorige pin; client92c valt buiten deze backenddelta.

## Mogelijke actor telt vóór bewijs van parent of hoeveelheid

Bij een expliciet door de gebruiker genoemd paar telt de ReadExecutor via `position_plan_inventory_target(..., read_subject_only=True)` nu alle mogelijk relevante eigen Paper-bots vóór validatie van hoeveelheid of parent. Alleen een intern coherent, expliciet ander instrument wordt uitgesloten. Een tweede bot met hetzelfde paar maar `NaN`, ontbrekende hoeveelheid, ontbrekende parent of tegenstrijdige instrumentvelden kan daardoor niet stil verdwijnen en een vals uniek leestarget veroorzaken. Bij meer dan één kandidaat is selectie alleen nog mogelijk via het bestaande afzonderlijke certificaat van één werkelijk gehouden positie: alle hoeveelheden geldig, één positief, overige nul en de portefeuilledekking volledig. De volledige eigenaarinventaris, actuele instrumentbron en parent-/childgrafiek blijven daarna verplicht.

De echte ReadExecutor-proeven met één exactpaar-bot en `position_qty=None` of `0` binden nog steeds het eigen setup-/strategy-/botleestarget. Met een tweede same-pair-bot met `NaN` leveren zij `unresolved` en starten geen afhankelijke setup-, strategy- of botreads. Een fout full-symbol/pair, alleen model-/paginapaar, Live-rij, dubbele IDs of onvolledige meerbotdekking blijft eveneens onopgelost. De impliciete route blijft uitsluitend een positief eindige gehouden positie kiezen.

## Positie- en waarderingsgrens

`read_subject_only` autoriseert een bronlezing over een plan; hij wijzigt geen portefeuillehoeveelheid, waardering of historische orderidentiteit. De bestaande antwoordrenderers vereisen apart een gecontroleerde positieve hoeveelheid om een open positie te claimen. Onbekende hoeveelheid wordt niet als nul of als waarde ingevuld. Het exacte paar in de vraag kiest geen bot uit een andere quote en bewijst geen historisch fillpaar.

## Metingen en beperking

- Acht relevante testbestanden: **201 geslaagd**.
- Nieuwe regressies meten tweede same-pair actor met `NaN`/ontbrekende parent tegenover coherente `0,1/0`-verdeling; de echte ReadExecutor-proef ziet bij `NaN` `unresolved` zonder afhankelijke reads.
- De eerdere bot+cash, same-event-conflict, stock/ETF-partiële identiteit, unieke held-parent en multi-bot-cases bleven in de gerichte suite groen.
- Geen full backend, provider100, CI of beschermde live QA is in deze review uitgevoerd. `NO_BLOCKER_SOURCE` geldt voor de beoordeelde lokale broncode; die verdere gates moeten afzonderlijk slagen.
