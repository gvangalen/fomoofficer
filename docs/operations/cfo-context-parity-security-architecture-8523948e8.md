# Security en structurele bronreview — 8523948e8c2033e6cc9dc0d4ae17681c87f486b1

**Oordeel: scoped source CLEAR.** Read-only review van de schone delta tegenover 67ba50e8001553d4ccbc6cbce6993e6a33d32138, plus relevante geërfde grenzen. De eerdere 67ba NOT CLEARED blijft een correcte historische meting. Dit oordeel is geen provider-, runtime-, release- of live-acceptatie.

## Actuele botwaarde en eigen bronklok

`_paper_bot_valuation_certificate` in `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py` eist voor een huidige Paper-waarde positieve, samenhangende actorwaarnemingen: bot `valuation_available=True`, status `available` of ontbrekende legacy status, finite niet-negatief EUR-bedrag, ondersteunde EUR/USD/USDT-koersvaluta, een parseerbare eigen `price_as_of`, bij niet-EUR een parseerbare `fx_as_of` en finite positieve FX-factor. Beide bronklokken moeten uiterlijk op `read_at` vallen. Alle voltooide waarnemingen van dezelfde bot moeten waarde, prijs-/FX-bronrol en klok overeen laten komen. De teruggegeven botklok is de vroegste van diens eigen prijs en vereiste FX; account-`valuation_as_of` levert haar niet meer.

Mijn eerdere twee-held-bot publieke AAPL3-call-proef is nu positief: geselecteerde AAPL-bot12714 (€8 waarde/€10 kost, eigen prijs06:24:41Z en FX06:26:41Z) naast oudere gehouden BTC-sibling04:00Z en accountminimum04:00Z. Volledig antwoord noemt AAPL-bronmoment **07:24:41 CET**, niet BTC/account **05:00 CET**. Bij account `missing_price` door een andere ongetaxeerde gehouden bot mag de geselecteerde actor zijn eigen officiële waarde nog geven, uitsluitend met eigen prijs/FX en zonder het ontbrekende accounttotaal te reconstrueren.

## Afzonderlijk laatst berekend bedrag

Voor de bestaande `portfolio_bot_id`-feitelijke route gebruikt `_paper_bot_last_calculated_certificate` een aparte, expliciet als **laatst berekend** gelabelde EUR-waarde. Die vereist dezelfde botidentiteit en stabiel bedrag/bronrol over voltooide reads, maar mag bij ontbrekend oud actorbronmoment `Waarderingsmoment onbekend` zeggen. Zij noemt het bedrag dan niet actueel en leent noch accountminimum noch uitleestijd als botbronmoment. Een expliciet onbeschikbare botstatus of tegenstrijdige bronrol laat ook dit certificaat niet toe. Geregistreerde kostprijs, botkas en hoeveelheid blijven eigen feiten en krijgen geen uitvoerings- of historical-fill-bewijs door deze waarderingsprojectie.

## Geërfde grenzen en eigen checks

- De 5c8 status-P2 blijft gesloten: account- of bot-`valuation_status='unavailable'` met `valuation_available=True` levert geen actuele €8-waarderingszin. Ontbrekende legacy status met positief booleanbewijs blijft mogelijk. Ontbrekende/ongeldige/toekomstige eigen prijs- of FX-klok, niet-positieve/NaN FX en afwijkende FX-factor/klok tussen completed same-bot reads geven geen actuele waarde.
- Eerdere €8/€10-rolomkering, verkeerde read clock, verzonnen waarderingsklok en extra vrije tegenstrijdige waarderingszin worden niet woordelijk als completed coaching gepubliceerd. De typed huidige positiebody en alle bestaande bron-, entiteit-, bedrag/valuta- en turnchecks blijven aanwezig.
- Risico van gebruiker en bot blijven aparte owner-readrollen zonder geschiktheidsrang. Besluit-FK kan dezelfde huidige setup-ID aantonen, nooit de historische regelversie of besluit→Paper-fill/orderpaar bij ontbrekende koppeling. Assetloze stijlvoortzetting blijft aan onmiddellijke voltooide eigenaar/conversatie-subjectidentiteit én verse actuele graphread gebonden. Geen auth-, voorstelbevestigings- of executiewijziging in deze delta.

Eigen validatie: `pytest -q --disable-warnings` op `test_cfo_provider100_risk_lineage_position.py`, `test_cfo_coach_fact_boundaries.py` en `test_cfo_provider100_multicall_projection.py`: **451 passed**. Diff, echte producentsemantiek in `portfolio_overview_service.py` en schone Git-status gecontroleerd. De door Build gemelde grotere suites zijn niet door mij uitgevoerd. Geen code/testbestanden gewijzigd; geen HTTP/DB/provider/production/protected calls gedaan. Volledige backend, worker, provider100 en onafhankelijke inhouds-QA blijven afzonderlijke gates.
