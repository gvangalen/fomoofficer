# Security en Architecture — beperkte bronreviews

## Productbron 131f6f60e16ff9e1d96529e0eb5fcc4398ac4a47

**Scoped source clear.** De enige productwijziging voegt de bestaande, eigenaargebonden `strategies.decision_curve`-kolom toe aan de merge voor een gedeeltelijke strategie-update. Expliciete requestvelden blijven voorgaan; een expliciete `None` voor een custom curve blijft HTTP 400. Autorisatie, actie- en bevestigingsgrenzen zijn niet gewijzigd. De onafhankelijk gedraaide `test_strategy_service.py` had 23/23 geslaagde tests. Dit is geen database- of providerbewijs.

## QA-helperbron 4a236a1665dbaa4a0b401e3e5be2d4145e8698cb

**Scoped source clear.** De parityhelper vergelijkt de ene eigenaargebonden terminale SSE-envelop met `polling.model_dump(mode="json")`, dezelfde JSON-projectie die de SSE-producent gebruikt en die het FastAPI response model op HTTP presenteert. Eén event, terminale status, eventnaam en volledige envelopgelijkheid blijven vereist. De gewijzigde `error_code` blijft een negatieve test. De twee onafhankelijk gedraaide owning testmodules hadden 32/32 geslaagde tests. Er is geen nieuwe API-, model-, autorisatie- of productantwoordlogica.

## Eigen lokale profielbundle voor 4a

**Scoped pre-execution source clear** voor `outer_launcher.py` SHA-256 `b2e493851feeef35f79367ee17f0afe30032ed83e72c740534070a0927265b32`, `one_probe_candidate.py` SHA-256 `ad48c5489171e613906ead6b4567fdb2c7551fe5982110443b8088dd89f0ea1b` en ongewijzigde `local_fence.py` SHA-256 `9e5e6ce8528cabe20dd02ff39206853a3144de8d3a4a59f97553dd432005c156`. De delta ten opzichte van de eerder beoordeelde bundle bestaat uit de schone 4a-bronpin, eigen artefactpad, nieuw run-/namespace-/queueprefix en Redis 6/7 in zowel driver als lege-DB-controle. Pad-, secret-, image-, eenmaligheids- en netwerkgrenzen blijven inhoudelijk gelijk. De eerder ingetrokken Redis 16/17-variant maakt geen deel uit van dit verdict.

Deze drie verdicts zijn **bron- en pre-executionbeoordelingen**, geen acceptatie van de lokale volledige profielrun, provideruitvoer, volledige backend of beschermde live QA. Security heeft voor deze drie reviews geen `prepare`, `execute`, provider- of databaseaanroep gestart. Een eerdere, onbedoelde `prepare`-aanroep bij de andere fence-bundle is afzonderlijk en transparant vastgelegd in [het gesaneerde procedurerapport](/tmp/cfo-fence-security-review-3a15.md); die stopte vóór DB-/Redis-/providertoegang en levert geen runtimebewijs.
