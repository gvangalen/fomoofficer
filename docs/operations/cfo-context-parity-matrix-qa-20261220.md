# Onafhankelijke lokale QA: CFO-contextmatrix

Status: matrixontwerp beoordeeld; geen releaseacceptatie. De werkboom was tijdens deze review nog niet schoon of gepind. De volledige bronreview volgt op de definitieve commit.

## Scope

Read-only beoordeling van `run_cfo_coach_quality_matrix.py`, `cfo_coach_quality_matrix.json` en `test_cfo_coach_quality_shared_owner_matrix.py` in de lokale contextpariteitswerkboom. Het toegestane, gesaniteerde browserhandoff diende als referentie voor de negen foutvormen. Er is geen provider-, HTTP- of productierun door deze review uitgevoerd en er is geen beschermde QA-data gelezen.

## Bevindingen

- De oorspronkelijke 45 journeys en 84 vragen blijven aanwezig. De uitbreiding brengt dit op 54 journeys en 100 vragen. De zes beoordelingsassen, vier harde fouten en minimumscore 10/12 zijn niet verlaagd.
- Alle negen nieuwe journeys voegen gerelateerde instrumenten, plannen en bots toe aan dezelfde lokale synthetische eigenaar. Vragen met botverwijzingen gebruiken de werkelijk gezaaide IDs. De bestaande profielvoorkeuren van de primaire gebruiker blijven behouden.
- De aanvankelijk gevonden pagina-contextfout is hersteld: de BTC/USDT-botpagina verwijst nu met `bot_id` naar de werkelijk gezaaide gerelateerde bot, terwijl de gevraagde BTC/EUR-positie aan de primaire bot verbonden blijft.
- De aanvankelijk gevonden voorstel-fout is hersteld: de primaire risicofixture bevat een opgeslagen `buy`/`planned`-besluit van €10 en een strategie zonder opgeslagen stop. Dit oefent de bedoelde combinatie van positie, voorstel en stoprisico.
- De 27-novembervraag heeft een expliciet vastgezette historische beslisdatum. Een niet gekoppelde historische koop bewijst daardoor nog steeds geen besliskoppeling of historisch handelspaar.
- De door Build aangeleverde lokale PostgreSQL-fixturediagnostiek rapporteert 9/9 geslaagde controles op eigenaar, profiel, vraagreferenties en relevante bot/pagebindingen. Bij gerelateerde nulposities sluiten de gezaaide koop- en verkoopboekingen in aantal en kas op nul. Deze diagnostiek is bewijs van fixturecoherentie, niet van CFO-antwoordkwaliteit.
- De 16 gemelde unitchecks en de nieuwe testcode bewaken manifest, bot-ID-substitutie en paginabinding. De echte antwoord- en bronselectie blijft onderwerp van de volledige lokale provider/HTTP-matrix.

## Oordeel en grens

Geen resterende blokkade in het beoordeelde matrixontwerp. Dit oordeel dekt geen nog veranderende productcode, geen definitieve bronpin en geen live acceptatie. Eerdere antwoorden of diagnostische runs mogen niet als bewijs voor de nog te pinnen kandidaat gelden. De volledige bronreview, lokale antwoordmatrix en onafhankelijke live QA volgen afzonderlijk.
