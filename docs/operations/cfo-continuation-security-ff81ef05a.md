# Onafhankelijke Securityreview — ff81ef05aa5161a35913415947e836bda5bcf32d

## 1. Basis en scope

Read-only bronreview van de bevroren kandidaat in `cfo-bot-continuation-auth/fomoofficer`. Scope: de beschermde QA-`auth_preflight` en de nieuwe, uitsluitend lezende botbesluit-vervolgroute. Ik heb geen productcode, fixture, account of productiegegevens gewijzigd.

Beoordeelde productpaden: `backend/scripts/run_finn_production_qa.py`, `backend/services/finn_v2_bot_read_continuity.py`, `finn_v2_responses_front_door.py`, `finn_v2_responses_answer_verifier.py`, `finn_v2_run_service.py` en de gerelateerde Paper-portefeuille-antwoorddekking in `finn_v2_coach_source_fallback.py`. Ik heb de publieke `review_tool_adapter.py`, `auth_utils.py` en de relevante regressietests gelezen om de bestaande grenzen te controleren.

## 2. Zelf uitgevoerde controles

- `git rev-parse HEAD`, `git status --short`, `git diff`, `rg` en gerichte `sed`/`cat`-lezingen van de genoemde bronnen en tests. HEAD was de volledige SHA hierboven. Alleen een documentatiestatuswijziging was zichtbaar bij de laatste check; de productcode was bevroren.
- Geen testcommando, lokale API-proef, officiële QA-workflow of productieprobe door Security uitgevoerd. Een eerder `python`-commando in een andere werkboom was niet beschikbaar en leverde geen testresultaat op.
- De gerapporteerde lokale 401→200→401 API-proef, 25 nieuwe QA-tests, providerbeoordeling en volledige backendtests zijn bewijs van Build/QA, geen door Security herhaalde metingen. Ik heb de implementatie en testgevallen gelezen; ik claim geen zelfstandige runtimeacceptatie.

## 3. Kritieke bevindingen

Geen open kritieke bevinding binnen deze scope.

## 4. Hoge risico's en vastgestelde grenzen

- **Auth:** `auth_preflight` gebruikt een gewone vijf minuten geldige JWT met een onvoorspelbare `sid` en een eigenaargebonden rij in `auth_refresh_sessions`; na de proef wordt die rij in `finally` ingetrokken. De nieuwe branch vereist een toegestaan origin, `manifest_id=none` en uitgeschakelde fixtureacties. De eigenaar moet actief, geverifieerd, role `user` en als synthetische QA-fixture gemarkeerd zijn, zonder exchange keys of Live-bots. De productauthfunctie `_validate_access_session` is niet versoepeld. De bestaande transportaudit houdt zijn extra eigen-run- en vreemde-runvoorwaarden. De publieke foutcategorie voor deze branch gebruikt een vaste allowlist, zodat onverwachte exceptietekst niet in het rapport belandt.
- **Botvervolg:** een eerdere beurt wordt alleen via de eigenaar- en gesprekgebonden opgeslagen contractroute teruggehaald, mits voltooid, feitelijk en onmiddellijk voorafgaand. De botidentiteit komt uit de opgeslagen tooltrace, niet uit antwoordproza of een browserhint. Andere expliciete bot-, asset- of parenreferenties, Live, handelsacties en adviesintentie vallen buiten deze route. Verse owner-scoped Paper-reads herlezen exact bot-ID, besluit-ID en tijdvenster plus de totale Paper-portefeuille. De renderer eist één matching besluit en één matching botpositie; de verifier berekent de tekst opnieuw en weigert een herbruikbare provider-cursor.
- **Orderbewijs:** alleen een positieve gehele execution-ID en positieve eindige hoeveelheid kunnen als gevulde Paper-aankoop worden beschreven. Een strijdig historisch orderpaar bij hetzelfde besluit-ID wordt als bronconflict weergegeven. Ook wanneer zowel een passend als een strijdig order aanwezig zijn, wordt geen exacte koppeling geclaimd. Een ontbrekend besluit-ID blijft een afzonderlijke registratie, geen bewezen advies→orderketen.
- **Actiegrens:** de nieuwe route roept uitsluitend twee bestaande leestools aan en komt alleen bij read-only polariteit zonder pending operation in beeld. Ik zag geen nieuwe autorisatie voor botactivatie, bevestiging, orders of Live-acties.

## 5. Open vragen en beperkingen

Deze review bewijst de brongebonden grenzen, niet de werking in een echte ingelogde browser of de volledige FINN-release. Ik heb geen onafhankelijke tweede-eigenaar runtimeproef, echte opgeslagen orderrij, SSE/pariteit van deze nieuwe beurt of productie-`auth_preflight` op deze SHA gemeten. De algemene oudere QA-profielen gebruiken nog hun bestaande issuer en vallen buiten deze authwijziging. De gesaniteerde Build/QA-artefacten moeten bij release als afzonderlijk bewijs worden beoordeeld.

## 6. Advies

Geen Securityblokkade voor het bevriezen van deze kandidaat binnen de beoordeelde scope. Laat de onafhankelijke QA de beschermde `auth_preflight`, de botvervolgflow en de afgesproken regressies op exact deze SHA beoordelen; rapporteer productieacceptatie uitsluitend op grond van die afzonderlijke runtime-uitkomst.
