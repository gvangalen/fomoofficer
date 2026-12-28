# Architecture diagnosis — feitelijke paarscore na coachvraag, 5c1353a18

## Scope en bewijs

Read-only diagnose op schone `5c1353a184cfed467f6277f977b65e68a13fb075` in `cfo-score-freshness`. Ik las de publieke lokale 39-journey artefactregel, de bestaande scorepaarselector, source-renderer en `_minimal_read_answer`. Ik voerde alleen zuivere lokale helpers op dat artefact uit; geen bronwijziging, gedeelde runtime, database, provider, protected QA of productie. De onafhankelijke inhoudsverdict over alle 78 beurten loopt nog.

Bij `explicit_other_quote_sol_usdt/2` vraagt de gebruiker uitsluitend de laatst beschikbare score en oudste indicatorbron voor **SOL/USDT**, met SOL/EUR expliciet uitgesloten. De actuele tooltrace bevat één eigenaarbrede coachingcontext en een `get_current_asset_scores`-read met zowel EUR- als USDT-rij. De huidige USDT-rij heeft benchmark `41,7`; de oudste bron is `2026-12-20 06:53:19 CET`. De uitgeleverde tekst vraagt toch welk opgeslagen plan tegen een scoreband moet worden getoetst.

## Oorzaak

De bestaande `factual_score_read_pairs` bindt deze vraag correct aan precies `SOL/USDT`; de negatief genoemde EUR-markt is geen antwoordsubject. `render_source_moment_partial(..., require_facts=True)` kan uit dezelfde **huidige** trace direct `41,7/100` en `06:53:19 CET` leveren. Zuivere lokale checks op die geprojecteerde tekst voor source moments, entity, profile, price, amount en currency slagen.

`factual_score_answer_needs_recovery` triggert echter alleen als het juiste numerieke benchmarkgetal ontbreekt of de scorestatus unavailable is (`finn_v2_source_moment_partial.py:235-253`). De modeldraft bevatte al `41,7`, maar ook een verkeerd als UTC gelabeld bronmoment en een niet-gevraagde oude planband. Daardoor slaat de vroege feitelijke herstelroute over (`finn_v2_run_service.py:2185-2215`). Een latere previous-score/scoreconditionafwijzing valt vervolgens terug op de generieke vraag naar een opgeslagen plan. De al gelezen actuele paargebonden score krijgt geen prioriteit op dit feitelijke antwoordcontract.

## Kleinste gedeelde contractherstel

Gebruik de bestaande `factual_score_read_pairs` als positieve instrument- en intentgrens en laat voor een **volledig door de bestaande bronrenderer gedekte** feitelijke scorevraag de huidige, paargefilterde `render_source_moment_partial` het antwoord leveren vóór previous-response-/planadvieschecks. De renderer gebruikt uitsluitend de huidige tooltrace, houdt uitgesloten paren buiten het antwoord en toont bronmomenten in de juiste tijdzone. Laat dezelfde source-, entity-, price-, amount-, currency- en turn-contractchecks gelden voordat die tekst wordt uitgeleverd. De vorige planband mag dit feitelijke antwoord niet selecteren of inkorten.

De positieve grens moet de volledige gevraagde velden omvatten. De huidige renderer dekt benchmarkwaarde, beschikbaarheidsstatus en oudste indicatorbron; een vraag naar afzonderlijke componentwaarden, scoreweging of een verklaring van de berekening mag niet stilzwijgend tot alleen waarde en tijd worden gereduceerd. Houd zulke vragen op hun bestaande aparte bron-/coveragepad, of breid dezelfde typed renderer uitsluitend met werkelijk gelezen componentbewijs uit. Dit vraagt geen assetregels, nieuwe adviesdienst of nieuwe DB-read.

Gerichte regressies: (1) huidige exacte USDT-waarde + bronmoment, fout model-UTC en oude EUR-planband → alleen huidige USDT typed antwoord; (2) correct modelgetal maar fout bronclock → hetzelfde; (3) uitgesloten EUR naast positieve USDT → geen EUR-score of planband; (4) twee positieve paren → twee afzonderlijke actuele rijen; (5) component-/weegvraag blijft volledig of vraagt gericht door; (6) onbeschikbare score blijft onbeschikbaar, zonder oud snapshot als actueel te promoveren; (7) andere eigenaar, paar of market-ID levert geen vervangende bron.

## Afzonderlijke tweede regel

`factual_score_scope_sol/2` is op basis van dit artefact geen bewezen antwoordroutefout. De actuele EUR-`read_asset_scores`-rij zegt `source_status='available'`, benchmark `41,7` en alle drie componentstatussen `fresh`; USDT is `unverified_scores` met markt/technisch `score_rebuild_pending`. De uitgeleverde tekst volgt die rijen. De automatische beoordeling verwacht dat ook EUR ongeldig is wegens fixtureconfiguratie na de daily-berekening. Dat is een mogelijk producer-/fixturecontractverschil dat onafhankelijke QA met bronprovenance moet vaststellen; ik zou de antwoordroute niet wijzigen op die verwachting alleen.
