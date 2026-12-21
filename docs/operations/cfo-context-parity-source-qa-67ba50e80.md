# Onafhankelijke bron-QA — 67ba50e80

## Oordeel

**SOURCE_BLOCKED** voor schone pin `67ba50e8001553d4ccbc6cbce6993e6a33d32138`. De nieuwe statuscheck sluit het eerder gemeten `valuation_available=True`/`valuation_status=unavailable` lek, maar de positieve waarderingsklok is nog onvoldoende gecertificeerd en een bestaande, onveranderde regressietest faalt. Dit oordeel is lokaal en read-only; het eerdere 3fb-provider100- en 5c8-bronoordeel blijven aparte bevroren metingen. Geen runtime-, provider100- of liveacceptatie.

## Bevindingen

1. **P2 — Ongedateerde of ongeldige actuele positiewaarde blijft mogelijk.** In `finn_v2_coach_source_fallback.py` accepteert `_paper_bot_valuation_certificate` bij `valuation_available=True`, `valuation_status=available` en waarde €8 de accounttak ook wanneer `valuation_as_of` ontbreekt of geen geldig bronmoment is. Met de openbare AAPL-fixture en alle completed `read_portfolio`-views op `valuation_as_of=None` gaf de helper `('8,00', None)` en de renderer bleef zeggen: `Je huidige positie ... nu €8,00 waard tegenover €10,00 kostprijs`, zonder waarderingsbronmoment. Bij `valuation_as_of='not-a-time'` en bij een toekomstklok in 2099 certificeerde de helper eveneens €8; twee verschillende klokken werden wel afgewezen. De taak verlangt dat waarde en bronklok samen worden bewezen. `read_at` is geen vervangende waarderingsklok. Verwacht: geen actuele waardeclaim zonder geldige, passende source-clock; hoeveelheid, geregistreerde kostprijs en kas blijven onafhankelijk leesbaar.
2. **P2 — Ongewijzigde historische renderertest faalt.** Mijn volledige gerichte selectie leverde `1 failed, 562 passed`: `backend/tests/test_finn_coach_evidence_plan.py::test_typed_recovery_waits_below_band_and_distinguishes_paused_paper_position_from_fill`. De onveranderde testcase verwacht de bekende `0,1 AAPL, nu €8,00 waard tegenover €10,00 kostprijs` in de typed recovery; de nieuwe certificaat weigert die waarde omdat de oude synthetische bron wel een bot-availability-vlag maar geen account-availability/status/waarderingsklok heeft. Een geïsoleerde herhaling leverde `1 failed, 4 passed`. De legacy bron is mogelijk ontoereikend voor een actuele claim; los dat broncontract en de originele assert coherent op zonder de veilige waarderingsgrens te verzwakken. Laat de regressie niet als groen gelden op basis van een kleinere selectie.

## Positief geverifieerd

- Exacte HEAD en lege `git status --porcelain` gecontroleerd. De diff vanaf 5c8 raakt alleen de waarderingshelpers, guided facts, run-service en nieuwe openbare regressies. Originele matrix 100, rubric, runner, frontend/mobile en oorspronkelijke assertions zijn niet gewijzigd.
- Nieuwe `test_cfo_provider100_risk_lineage_position.py`: **22 geslaagd**. Expliciete account/botstatus `unavailable`, one conflicting completed copy, bekende geselecteerde actor versus andere onprijsbare gehouden bot, ontbrekende eigen prijs-/FX-klok en extra tegenstrijdige antwoordzin worden in de nieuwe tests afgevangen.
- Codepad `known_read_facts` en minimale held-position renderer gebruikt hetzelfde geselecteerde-botcertificaat. Bij totale accountstatus `missing_price` mag de eigen Paper-bot alleen met eigen prijs- en zo nodig FX-bronklok worden gewaardeerd; de accountwaarde wordt niet verzonnen. De eerdere risk-profile- en decision-FK-grenzen blijven ongewijzigd in deze delta.

## Reproductie en grenzen

Uitgevoerd met `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` in deze exacte worktree. Gecombineerde selectie: nieuw testbestand plus `test_finn_coach_evidence_plan.py`, `test_cfo_coach_fact_boundaries.py`, `test_finn_guided_read_recovery.py`, `test_finn_v2_historical_week_runtime.py` → **562 passed, 1 failed**. Een publieke in-memory AAPL-DTO-variant bewees de ontbrekende/ongeldige klok zonder database, HTTP, provider of productieruntime. Ik heb geen bron- of testbestanden gewijzigd en geen beschermde QA-data gelezen.
