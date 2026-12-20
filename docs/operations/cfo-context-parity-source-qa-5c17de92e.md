# Onafhankelijke bron-QA — 5c17de92e815b898b467a1e729946ccbfe6762f7

**Verdict: NO_BLOCKER_SOURCE binnen deze bronreview.** Read-only lokale bronanalyse, publieke synthetische in-memory proeven en bestaande tests. Geen provider, HTTP, DB, productie of beschermde QA; geen runtime- of live-acceptatieclaim.

## Identiteit en scope

De worktree was schoon op de opgegeven SHA, opvolger van bevroren 5c5c68b4c565cf53c66f6b3806ee5d21f3361b67. De enige productcodewijziging voegt positief in de actuele vraag genoemde bot-ID's toe aan de reeds bestaande same-event-conflictcontrole. Het originele 100-case-matrix-JSON, de graderunner en de 19 acceptatieasserties verschillen niet van de vorige pin; client92c valt buiten deze backenddelta.

## Centrale same-event-grens

`current_owner_source_conflicts` vergelijkt een `read_review_history`-besluit en een `read_bot_status.latest_decision` op exact dezelfde eigen `bot_id` + opgeslagen `decision_id`, ook wanneer de optionele setupinventaris geen parent heeft geleverd. Hij vergelijkt aanwezige actie, paar, instrument, modus, IDs, opgeslagen reden en beslisklok op hun opgegeven precisie. Hij leidt geen ontbrekende parent of marktidentiteit af. De vraag levert alleen de positieve bot-ID's; een direct uitgesloten bot komt niet in deze aanvullende actorgrens.

Een publieke synthetische bronproef met hetzelfde bot-/decision-ID maar tegenstrijdige actie (`buy` tegenover `hold`) geeft `current_owner_sources_conflict` en blokkeert een voltooid antwoord, zowel voor de botvraag als de bot+cashvraag. Identieke actie/paar blijft voltooid; een andere bot-ID triggert geen vals same-event-conflict. Ook een afwijkend paar op hetzelfde event wordt afgewezen.

## Herhaalde producer→ReadExecutor→finalizer-proef

Voor `Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen.` leveren de echte lokale `FinnResponsesReadExecutor(bound)` en finale `_minimal_read_answer` bij coherente publieke bronnen `read_review_history=completed`, `read_portfolio=completed` en finaal **`completed/factual_bot_decision`**. De tekst bevat het eigen SOL/EUR-besluit en €740 volledige Paper-kas met bronmoment, zonder incidentele fill, positie, kostprijs of planvraag.

Met een extra voltooid maar tegenstrijdig `read_bot_status.latest_decision` voor dezelfde bot en hetzelfde decision-ID geeft dezelfde route **`clarification_required/current_owner_sources_conflict`**; zij presenteert de €740 niet alsof de samengestelde bronlezing volledig coherent is. De eerdere ontbrekende/tegenstrijdige-kas, Live/Paper, ontbrekend besluit, extra risicoprofiel, directe botuitsluiting, onbekende/vreemde bot en ongebonden-paargrenzen blijven in de gerichte tests behouden. Er is geen nieuwe autorisatie of uitvoeractie in deze delta.

## Metingen en beperking

- Zes relevante testbestanden: **87 geslaagd**.
- Eigen exacte publieke producer→ReadExecutor→finalizer-proef: coherente vraag completed; same-event-conflict niet completed.
- Geen full backend, provider100, CI of onafhankelijke beschermde live QA in deze review. `NO_BLOCKER_SOURCE` geldt voor de beoordeelde lokale broncode; die verdere gates moeten afzonderlijk slagen.
