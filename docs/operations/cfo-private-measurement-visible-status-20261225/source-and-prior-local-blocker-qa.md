# QA-review vaste consentstatus en lokale UI

**Bron: scoped CLEAR voor bevroren `178262a0a31411a27d2d6e4d9abe060ba5bba8d7`. Lokale UI: BLOCKED vóór consent. Geen productie- of providerproef.**

## Bron en tests

- Ten opzichte van main `3f3b154d5097251e8d80555e4d792b617aebebf1` wijzigen alleen frontend-component, auth-transport, vaste statushelper, tests/package-script en gegenereerde `out/`-export. Backend, mobile, ops en workflows blijven buiten deze delta.
- `diagnosticConsentDenial` geeft alleen vier vaste enumwaarden terug na exact JSON `detail.code=diagnostic_consent_denied`, HTTP403/404 en responslengte maximaal1024. Malformed, onbekende, te lange, niet-string en andere status blijven generiek. Het paneel verschijnt alleen bij `cfo_diagnostic=1` met eigen ingelogde gebruiker; reden wordt bij eigenaarwissel, nieuw gesprek en stop/start gereset. De succes- en stoproute behouden hun bestaande gedrag.
- `fetchAuth` bewaart status/body voor de lokale handler maar schrijft de ruwe body van exact het consentpad bij geen enkele foutstatus meer naar de console. Andere paden, auth, CSRF en retrylogica zijn in deze delta ongewijzigd. De vaste code wordt als tekst én `data-finn-diagnostic-denial` in het diagnostische paneel gezet; de ruwe body niet.
- `git diff --check` schoon. Eigen read-only Node-run `tests/finn-diagnostic-status.test.mjs` + `tests/admin-test-accounts.test.mjs`: **21 passed, 0 failed**. De bestaande transporttest gebruikt nu de echte helperimport; geen bestaande assert is geschrapt. De nieuwe UI-test is een bronassert; de feitelijke DOM-proef hieronder bereikte het paneel niet.

## Lokale browserproef

- Exact lokale bron/export `178262a0a31411a27d2d6e4d9abe060ba5bba8d7`, `127.0.0.1:18004` web, verstrekt nieuw disposable lokaal USER-testaccount. Gewone login slaagde.
- Daarna verplichte redirect naar `/onboarding/analysis?onboarding=1&step=analysis`, met zichtbare melding `Ontbreekt: asset kiezen`. Directe gewone navigatie naar `/bot?cfo_diagnostic=1` werd naar dezelfde onboarding teruggeleid. Het diagnostische paneel en consentknop waren niet bereikbaar.
- **0 consentpogingen, 0 berichten, 0 provider- of worker-calls door QA, 0 lease.** Geen account-, onboarding-, fixture-, settings-, actie- of feedbackwijziging door QA. Geen console/privatekeys of productietab gebruikt.

## Reikwijdte

Bronreview is geen bewijs dat de vaste reason in de werkelijke browser zichtbaar wordt. De lokale DOM-acceptatie blijft **BLOCKED** tot een reeds onboarded lokale USER-fixture of afzonderlijk geautoriseerde voorbereidingsfase beschikbaar is. De eerdere productie-3f3-poging blijft onafhankelijk BLOCKED/UNTESTED; de nieuwe statuscode is niet live waargenomen. Geen claim over de onderliggende productieoorzaak.
