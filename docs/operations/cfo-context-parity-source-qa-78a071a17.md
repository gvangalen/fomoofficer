# Onafhankelijke exacte bron-QA — 78a071a17

**SOURCE_BLOCKED** voor schone pin `78a071a175ad644086b5386b7606c53c6c142e3c` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-closed-cells/fomoofficer`, tegen bevroren da874. Read-only publieke in-memory review; geen productcode, provider, HTTP, DB, protected fixture of productie gewijzigd. Geen content/liveacceptatie.

## P2 blocker: geldige EUR-basis + USD-koers in één zin wordt afgewezen

De nieuwe gesloten-cell classifier in `backend/services/finn_v2_responses_answer_verifier.py`, `_usd_saved_base_money_claim` (circa regels 2170–2210), sluit de vorige fout waarbij een echte €8-positiewaarde als bijzin een onbewezen BTC-basis van `$10` vrijgaf. De prijs-cell-separator herkent echter een assetnaam tussen `de` en `koers` niet bij gewone komma- of `en`-vormen. Daardoor wordt een **bewezen EUR-basisbedrag** met een afzonderlijk **bewezen USD-koers** onterecht als USD-basisclaim behandeld.

Exacte bestaande publieke `_trace()` uit `test_finn_plan_price_answer.py`, vraag `Vergelijk mijn AAPL-plan met de koers`: de bron bevestigt basisbedrag **€25** en AAPL/USD koers **US$346,61**. Deze twee inhoudelijk juiste antwoordzinnen geven `_usd_saved_base_money_claim=True` en eindigen `clarification_required/saved_base_amount_subject_unverified` in plaats van hun correcte antwoord:

- `Het basisbedrag is €25, de AAPL-koers is US$346,61.`
- `Het basisbedrag is €25 en de AAPL-koers is US$346,61.`

Dezelfde feiten met een puntkomma ertussen (`Het basisbedrag is €25; de AAPL-koers is US$346,61.`) geven `completed`. Een gebruiker krijgt dus een onnodige vraag naar welk plan hij bedoelt terwijl zowel het plan als de bronfeiten vaststaan. Dit is exact de gevraagde positieve same-sentence/paragraph grens, geen voorkeur voor een specifieke stijl. De beveiliging van een onbewezen USD-basisclaim moet behouden blijven; een aparte brongetypeerde prijspropositie mag de EUR-basis niet onleesbaar maken.

## P2 blocker: USD-strategiebasis kan als marktkoers dienen zonder portefeuille-read

Een tweede eigen publieke probe bevestigt de door Security gemelde prijsbronverwisseling. Met dezelfde AAPL-fixture, gekoppelde **USD-strategiebasis $10** en `read_market_snapshot` **AAPL/USD koers $80** op `2026-12-20T11:36:16+00:00`, verwijder ik alleen de optionele `read_portfolio`-rijen. Vraag `Wat is de AAPL/USD-koers? Lees alleen.` en modelantwoord `De AAPL/USD-koers is $10.` geven `_usd_saved_base_money_claim=False` en eindigen **`completed` met de foutieve $10-tekst**. Een strategiebedrag is geen marktprijs, ook bij dezelfde asset/valuta. De nieuwe prijs-exemptie mag slechts slagen wanneer de USD-token exact bij `read_market_snapshot.price`, instrument, bronklok en prijsrol hoort; globale numerieke onderbouwing door `base_amount=10` is onvoldoende. Dit is een afzonderlijke feitelijke prijs-P2, geen verkeerde positie-eenheid.

## Negatieve en overige positieve grenzen

Mijn da874-tegenvoorbeeld `Het basisbedrag van mijn BTC-strategie, naast de AAPL-positiewaarde van €8, is $10.` wordt nu correct als USD-basisclaim herkend en eindigt `clarification_required`. Ook `voor de entry` en `bij deze koers` met verkeerde BTC-basis worden geweigerd. De b535 elf actorinjecties blijven via de canonieke USD-basisroute gesloten. De originele puntkomma-, regel-, haakjes- en tabelvarianten met €25-basis plus USD-prijs, de vier onjuiste prijs-/valutaclaims, €8 officiële waardering plus $80 koers en de eerdere risk/vijfpositives blijven in de gerichte tests groen. Dit neemt de twee normale komma-/conjunctie-zinnen hierboven niet weg.

## Metingen en limiet

Exact HEAD en schone status bevestigd; da874→78a product- en testdiff gelezen. Vier gerichte modules (`test_finn_plan_price_answer.py`, `test_cfo_usd_strategy_source_scope.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`): **104 passed**. Twee eigen positieve in-memory eindantwoordproeven hierboven falen, de puntkomma-controle slaagt; de foutieve $10-quote zonder portefeuille is completed; da874 negatieve controle opnieuw getest. Geen nieuwe provider100, volledig backend-, worker-, transport- of livecontrole. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen niet gewijzigd.
