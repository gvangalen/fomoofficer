# Onafhankelijke bron-QA — 8523948e8

## Oordeel

**NO_BLOCKER_SOURCE** op schone pin `8523948e8c2033e6cc9dc0d4ae17681c87f486b1`, beperkt tot lokale broncode en gerichte regressies. Dit is geen herbeoordeling van de bevroren 3fb-provider100-proef en geen runtime-, productie- of liveacceptatie.

## Metingen

- Exacte HEAD bevestigd; `git status --porcelain` leeg. De delta sinds geblokkeerde 67ba-pin raakt alleen de waarderingscertificaten/renderer en synthetische testbronnen. De originele matrix100, rubric/runner, 19 bewaarde assertions en clientbomen zijn niet gewijzigd.
- `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` op `test_cfo_provider100_risk_lineage_position.py`, `test_finn_coach_evidence_plan.py`, `test_cfo_coach_fact_boundaries.py`, `test_finn_guided_read_recovery.py`, `test_finn_v2_historical_week_runtime.py`: **573 geslaagd, 0 gefaald**. Dit bevat de exacte oude 67ba-regressietest die toen rood was.
- De oude positieve synthetische portfoliofixture is met eigen prijs- en FX-bronklokken, accountstatus en beschikbaarheid verrijkt. De oorspronkelijke positieve asserts zijn behouden; een extra negatieve variant met de oorspronkelijke bronvorm bewijst nu dat ongedateerde actuele €8 niet meer wordt getoond. De andere testwijzigingen voegen uitsluitend coherente eigen actor-klokken toe aan bestaande producentvormen.
- Onafhankelijke in-memory publieke AAPL-proef: geldige eigen prijs/FX → actuele €8 met eigen bronmoment; alleen de geaggregeerde accountklok `None` → dezelfde eigen waarde en bronmoment; eigen `price_as_of=None` → geen actuele waarde, alleen expliciet laatst berekende €8 zonder bewezen actueel moment; eigen prijsbron in 2099 na `read_at` → geen actuele waarde en geen opgeslagen waarde. Geen HTTP/DB/provider/prod/protected call uitgevoerd.

## Brongrenzen

1. **Eigen waarderingsbron.** `_paper_bot_valuation_certificate` eist per completed view eigen bot `valuation_available=True`, toelaatbare botstatus, niet-negatieve EUR-waarde, geldige tijdzonebewuste eigen `price_as_of`, en bij USD/USDT tevens positieve eindige FX-factor plus geldige `fx_as_of`. Prijs en FX mogen niet na de source `read_at` liggen. Het geciteerde bronmoment is het oudste van precies die eigen bronnen, niet accountminimum of uitleestijd. Herhaalde views moeten overeenstemmen in waarde, klok en rol; een expliciet onbeschikbare account- of botstatus geeft geen positieve actuele waarde.
2. **Ander onprijsbaar bezit.** Wanneer het totale Paper-account wegens een andere werkelijk gehouden positie `missing_price` is, kan een afzonderlijk volledig geprijsde eigen bot nog zijn eigen EUR-waarde en klok tonen. Het accounttotaal wordt niet uit die botwaarde afgeleid. Een ontbrekende FX-/prijsbron, niet-gehouden sibling of tegenstrijdige bronkopie laat de actuele eigen waarde weg.
3. **Oude opslagwaarde.** Alleen een expliciet geselecteerde bot kan bij een ontbrekende eigen klok nog een consistent opgeslagen EUR-bedrag als `laatst berekende positiewaarde` tonen, met `Waarderingsmoment onbekend; dit bedrag bewijst geen actuele waardering`. Die beperkte bronrol certificeert geen `nu`/`huidige` waarde; expliciet unavailable of conflicterende eigen velden blokkeren ook deze readback. Hoeveelheid, geregistreerde kostprijs en kas blijven onafhankelijk.
4. **Overige grenzen.** De 5c8-fixes voor eigen botrisico versus gebruikersprofiel, historical decision-FK versus onbekende fill-link, geselecteerde AAPL-positie en extra tegenstrijdige antwoordzinnen zijn in de relevante selectie gebleven. Foreign/uitgesloten actor, paar, owner en Paper/Live worden niet verruimd door deze delta.

## Resterend

De volledige backend- en worker-gates, een nieuwe onveranderde provider100 op exact deze pin en onafhankelijke ingelogde live-QA zijn in deze bronreview niet uitgevoerd. Dit bronclear zegt niets over die uitkomsten.
