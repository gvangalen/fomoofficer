# Onafhankelijke bron-QA — 5c8f71a6c

## Oordeel

**NO_BLOCKER_SOURCE** voor deze schone pin `5c8f71a6c1feaa55c2dcf3cea884af867fc8d6c2`, uitsluitend de lokale bron- en regressiegrens. Dit is geen nieuwe provider100-uitkomst, runtime- of liveacceptatie. De bevroren 3fb-proef blijft `NOT_ACCEPTED_LOCAL100` totdat de nieuwe pin afzonderlijk door de vereiste gates gaat.

## Onafhankelijke controles

- `git status --porcelain`: leeg. `git rev-parse HEAD`: exacte pin hierboven.
- Diff tegen `3fb54e3e0185a349b8ed9407b9310ec761d1f406` gelezen: repository, DTO's, adapters, planrenderer, read facts, verifier en run service. De bestaande 54/100-matrix, runner, originele 19 assertions, frontend en mobile zijn niet gewijzigd.
- `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` op `test_cfo_provider100_risk_lineage_position.py`, `test_finn_coach_evidence_plan.py`, `test_cfo_coach_fact_boundaries.py`, `test_finn_guided_read_recovery.py`, `test_finn_v2_historical_week_runtime.py`: **556 geslaagd**, geen fouten. Het nieuwe openbare synthetische testbestand afzonderlijk: **15 geslaagd**.
- De tests oefenen de vijf historische besluitgevallen, de assetloze vervolgzin over risicostijl, AAPL-positie/waarde/kostprijs/waarderingsklok, gemengde extra claims, vreemde/uitgesloten actor, null-FK, en tegenstrijdige event-ID-velden. Ik heb de producer- en consumer-code daarnaast direct nagelezen; ik heb geen provider, HTTP, database, productie of beschermde QA-fixture gestart.

## Brongrenzen

1. **Risicostijl.** `BotRepository` selecteert het bestaande `risk_profile`; `BotToolAdapter` en de getypeerde `LinkedBotData`/`BotStatusData` geven het eigen botveld door. De renderer vergelijkt een conservatief gebruikersprofiel alleen met een exact gekoppelde eigen Paper-bot en benoemt een afwijkende botinstelling zonder geschiktheid of veiligheid te beweren. Ontbrekend of onbekend botrisico wordt niet als `balanced` aangevuld. De assetloze vervolgbeurt gebruikt alleen een onmiddellijk vorige owner- en conversation-geverifieerde setupselectie, waarna actuele rijen opnieuw diezelfde setup moeten bevestigen. Vreemde conversation/owner levert geen geleend risicofeit.
2. **Historische besluitlijn.** De laatste besluitquery levert `setup_id`, `strategy_id`, `market_id` van de **besluitrij**; de status- en history-adapters houden deze als `decision_*` los van de huidige bot/strategie/setup. De consumer zegt bij een expliciet passende ID dat het besluit bij dezelfde setup hoort, maar trekt daar geen oude planregel of gevulde order uit. Bij null/mismatch blijft de historische link onbekend. Herhaalde tegenstrijdige besluit-ID-velden worden als bronconflict afgewezen. Losse Paper-fills zonder `decision_id` of orderpaar blijven ongebonden. De vijf eerdere 3fb-gevallen zijn in de getypte openbare regressies aanwezig.
3. **Bestaande positie in advies.** Voor een bewezen eigen actuele Paper-bot met niet-nul positie eist de antwoordgrens hoeveelheid, officiële EUR-positiewaarde, geregistreerde EUR-kostprijs en het aparte `valuation_as_of` wanneer deze bronnen beschikbaar zijn. Een losse juiste `€8` of `€10` elders in de tekst certificeert geen geldrol. De strikt begrensde bronrenderer vervangt ook een antwoord met een tweede tegenstrijdige bedrag- of klokzin; de gewone AnswerVerifier kan zo'n tegenstrijdige vrije eindtekst niet alsnog voltooien. Ontbrekende waardering of onjuiste sibling-parent wordt niet als bekende waarde ingevuld.
4. **Onderwerp en actie.** Een uitgesloten eerder pair/bot leidt tot gerichte verduidelijking zonder oude kas- of positiecijfers. Een expliciet ander asset wordt niet via de vorige positie teruggetrokken. De nieuwe bronprojecties blijven alleen lezen; een gepland besluit wordt geen fill. Bestaande parent/paar/owner checks blijven in de regressies groen.

## Resterende verificatie

Dit oordeel is beperkt tot broncode en de genoemde lokale tests. De nieuwe pin heeft hier geen volledige backendgate, worker-/provider100-proef of onafhankelijke ingelogde live-QA doorlopen. Die stappen moeten dezelfde exacte pin meten voordat een inhoudelijke of releaseacceptatie kan worden uitgesproken.
