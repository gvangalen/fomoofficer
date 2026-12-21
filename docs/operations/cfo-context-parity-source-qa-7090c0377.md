# Onafhankelijke opvolgbron-QA — CFO contextpariteit

**Exacte schone pin:** `7090c03776b6dae9754102ddc02d1f6ee7a48115`. **Oordeel:** `SOURCE_BLOCKED`. Dit is lokale bron-QA, geen provider-, release- of live-acceptatie.

## Blokkades

### P1 — Ingetrokken zichtbare score wordt toch vergelijkingsbasis (B46)

`visible_score_baseline_asserted` in `backend/services/finn_v2_source_moment_claims.py` accepteert vrije `neutral_owner_fact`-clausules wanneer ze woorden als `plan` bevatten. Daardoor komen inhoudelijke intrekkingen door. Met bestaande owner-verified SOL/EUR-score-evidence en correcte oudste-bronklok leveren beide antwoorden hieronder `visible_score_baseline_asserted=True` en `verified_score_read_comparison=True` voor 50→25:

- `De score was 50. De oudste indicatorbron is van 2026-12-18 14:02:08 CET. Je plan zegt dat dit niet zo is.`
- `De score was 50. De oudste indicatorbron is van 2026-12-18 14:02:08 CET. Het plan herroept die waarde.`

Dit is een inhoudelijke false positive: een antwoord dat zijn eigen score ontkent mag geen positieve baseline zijn. Los dit op met brongetypeerde toegestane overige feitclausules of een veilige onbekende baseline; een nieuwe vrijblijvende woordenblacklist is onvoldoende. Behoud de positieve composite score+echte klok en negatieve andere-paar, citaat, conditional, verkeerde klok en retractieproeven.

### P1 — Bestaande twee-bot-historietest rood na nieuwe klokvermelding

`backend/tests/test_finn_v2_source_moment_partial.py::test_multi_bot_historical_recovery_never_uses_latest_decisions` verwacht `het gevonden historische opgeslagen besluit is wachten`. De nieuwe renderer voegt bij ontbrekende bronklok terecht `met onbevestigd beslismoment` tussen `besluit` en `is` toe. Daarmee faalt een bestaande regressietest. De inhoudelijke veiligheidsgrens is sterker, maar de volledige relevante suite blijft rood. Versterk de bestaande test zodat hij historische `hold`/`sell` en expliciet onbekend beslismoment controleert, zonder latest-versus-historical te verzwakken, en voer de suite opnieuw uit op een opvolgpin.

## Herbeoordeling eerdere pin `5a165a882`

- **B20 tijd per bot:** `decision_at` komt nu uit de geselecteerde decisionrow van elke bot en staat in dezelfde propositie als de bot-ID. Ontbrekende tijd wordt als onbevestigd gemeld; conflicterende rows leveren geen geleende tijd. Een uur verschoven klok wordt door de centrale verifier geweigerd. De eerdere ontbrekende-tijdbevinding is inhoudelijk opgelost, behoudens de rode bestaande test hierboven.
- **B46 samengestelde positieve baseline:** een zichtbare score met correct bronmoment en bewezen extra plan-/stopfeiten wordt nu herkend. Tests dekken verkeerde klok, ander paar, citaat, correctie en conditional. De nieuw gevonden semantische intrekking hierboven laat zien dat deze grens nog niet sluit.

## Andere doelen, matrix en eigen uitvoering

B08/B09/B10/B12/B26/B27/B31 behouden hun gerichte bronregressies op deze pin; in de gewijzigde bron zag ik geen nieuwe afwijking voor die gevallen. De matrix is byte-gelijk aan de vorige pin: 54 journeys/100 vragen, oorspronkelijke 45/84 behouden, zes assen, vier harde fouten, minimum 10/12.

Ik draaide zes relevante modules: **282 geslaagd, 1 mislukt** (bestaande twee-bot-historietest). De twee nieuwe testbestanden afzonderlijk: **25 geslaagd**. De twee B46-intrekkingsvoorbeelden zijn onafhankelijk met publieke synthetische in-memory evidence gereproduceerd. Ik heb geen bronbestanden gewijzigd en geen provider, protected QA, productie of echte accountgegevens aangeraakt. De laatste browsermatrix en transport/storage zijn buiten dit bron-QA-oordeel.
