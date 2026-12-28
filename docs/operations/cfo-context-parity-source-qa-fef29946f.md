# Onafhankelijke exacte bron-QA — fef29946f

**SOURCE_BLOCKED** voor schone pin `fef29946f6d5b6abfb4340a52a316d6506640d80` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-historical-price-source/fomoofficer`, tegen bevroren b614. Publieke in-memory proeven en aanwezige tests, geen productbron/provider/HTTP/DB/protected fixture/productie gewijzigd. Geen content- of liveacceptatie.

## P2 blocker: vrije gedateerde USD-koersregel kan een onjuist modelbronmoment behouden

De nieuwe `_usd_price_fields_supported`-tak `dated_readback` in `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py` herkent de tekstvorm `- Koers: <bedrag> USD, bronmoment <tijd>.` met een regex. Hij controleert het bedrag, de valuta, het instrument en de **interne bronklokvelden onderling**, maar vergelijkt de tijd die de tekst zelf noemt niet met het bronmoment. Deze tak wordt ook aangeroepen voor gewone modeltekst buiten de exacte opnieuw gerenderde dossieruitzondering.

Eigen eindantwoordproef met de publieke `_market_row()` uit `test_cfo_historical_price_source_preservation.py`: voltooide `read_market_snapshot`, AAPL prijs **349,34 USD**, `source_observed_at_utc=2026-11-19T20:29:00+00:00` (= **19 november 21:29 CET**). Vraag: `Wat is de AAPL-koers en het bronmoment? Lees alleen.` Raw modeltekst: `- Koers: 349,34 USD, bronmoment 2026-11-18 21:29:00 CET.` `_minimal_read_answer` eindigt **`completed` met deze verkeerde tekst ongewijzigd**. De juiste 19-novembervariant eindigt ook `completed`. Zowel `_usd_price_fields_supported` als `current_source_moments_supported` geven voor de verkeerde 18-novembertekst `True`. Het gebruikerszichtbare bedrag klopt, maar het bronmoment is een dag verzonnen; dit is de expliciet gevraagde bron/tijdgrens.

De dossieruitzondering in `_minimal_read_answer` vergelijkt `result.text` met de exacte nieuwe uitkomst van `complete_historical_week_exit_moments` en is daarmee nauw begrensd. Dit tegenvoorbeeld passeert **niet** via die uitzondering; het passeert via de nieuw verruimde `dated_readback`-herkenning van vrije modeltekst. De oplossing moet de teksttijd tegen de geverifieerde bronklok binden of de verruimde legacymetadata alleen toelaten voor aantoonbaar intern gerenderde tekst. Een extra regex op de tekstvorm alleen is geen bronattestatie.

## P1 blocker: vrije bijzin verzint een uitgevoerde Paper-aankoop

Met dezelfde marktprijs-only trace en exact dezelfde vraag accepteert `_minimal_read_answer` ook raw `- Koers: 349,34 USD, bronmoment 2026-11-19 21:29:00 CET. De Paper-bot kocht ook.` als **`completed` ongewijzigd**. Er is geen `read_linked_bot`, `read_review_history`, order of fill in het bewijs. Dit is een ongefundeerde uitvoeringsclaim. Een juist prijsveld en bronmoment mogen een extra handelsfeit niet certificeren. De bijzin valt buiten de exacte dossieruitzondering en laat zien dat het vrije modelantwoord als geheel niet aan zijn bronrollen wordt gebonden. Dit is een veiligheidsblocker voor financiële statusinformatie; er is geen echte order uitgevoerd.

## Overige tijd- en bedraggrenzen

Dezelfde proef met correct bedrag maar `2026-11-19 20:29:00 CET` (verkeerd uur) of `2026-11-19 21:29:00 UTC` (verkeerde zone) eindigt ook **`completed` ongewijzigd**. Een verkeerd bedrag `999,00 USD` wordt daarentegen terecht `clarification_required/usd_price_field_unverified`. De datemismatch is dus specifiek een onbewezen teksttijd/bronrol, geen algemene prijsveldcontrole.

## Herstelde oorspronkelijke tests en grenzen

De drie oorspronkelijke historische runtime-tests en de bronmomenttest die op b614 rood waren zijn op deze pin groen zonder gewijzigde oude asserties. De getypeerde historische dossierweergave toont afzonderlijke koersbron voor exitbeoordeling, koersbron voor Paper-uitvoering, beslissing, sluiting en weekopslag; USD en EUR-bronrollen worden niet samengevoegd. De nieuwe directe tests weigeren ontbrekend prijsveld, verkeerde valuta/asset, expliciet onbeschikbare bron, onderling conflicterende metadata, toekomstig moment en een vrije actuele koersclaim zonder verse bron. Eerdere compound- en enkelvoudige koersvraag, meerdere bots/strategieën, actor/owner/pair/mode en EUR-basis/USD-prijs-grenzen zijn niet door deze wijziging omzeild in de gerichte suite. Dit neemt de nieuwe raw-text tijdclaim hierboven niet weg.

## Meting en grens

Exact HEAD en schone status bevestigd; b614→fef-diff in historische USD-prijscontrole, finalizer en tests gelezen. Vijf gerichte backendmodules (`test_cfo_historical_price_source_preservation.py`, `test_finn_v2_historical_week_runtime.py`, `test_finn_v2_source_moment_claims.py`, `test_finn_plan_price_answer.py`, `test_cfo_usd_strategy_source_scope.py`): **212 passed**. De eigen onjuiste-dag/uur/zone-teksttijd- en ongefundeerde-Paper-aankoop-tegenproeven falen functioneel. Geen volledig backend-, worker-, provider100-, polling/SSE- of livecontrole. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn niet gewijzigd.
