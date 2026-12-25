# Onafhankelijke lokale DOM-vervolgproef — consentstatus

**Scoped PASS voor zichtbare vaste foutcode op export/source `178262a0a31411a27d2d6e4d9abe060ba5bba8d7`.** De eerdere onboarding-BLOCKED-proef blijft afzonderlijk bewaard. Geen productie- of provideracceptatie.

Na de door Build afzonderlijk voorbereide aanvullende lokale USER-testdata bleef dezelfde gewone lokale login bruikbaar. Een nieuw browsertabblad bereikte via de normale route de eigen geselecteerde AAPL Paper-bot met 4H-strategie, zichtbaar gepauzeerd. Geen bot- of onboardingwijziging door QA.

- Op de pagina met `cfo_diagnostic=1` werd het normale CFO-paneel geopend. Eén klik op `Start privémeting van drie vragen` om `2026-12-25T08:34:56.221Z` gaf de generieke snackbar `PRIVÉMETING IS NIET BESCHIKBAAR` én de vaste zichtbare paneeltekst **`CAPTURE_INACTIVE`**.
- In een afzonderlijke normale botpagina zonder de diagnostische query verscheen na openen van het CFO-paneel geen privémetingknop of reden. Dit ondersteunt de UI-scopegrens voor deze lokale route.
- 0 chatberichten, 0 consentherkansingen, geen zichtbare lease, geen model-/providercall, workerverzoek, order, botactivatie, voorkeur-/fixturewijziging of feedback door QA. Geen console, verborgen API, cookies, tokens, private keys of productiegebruiker onderzocht.

De eerdere bronreview op dezelfde kandidaat blijft scoped CLEAR (21/21 relevante Node-tests, `git diff --check` schoon). Deze DOM-proef bevestigt alleen dat de vaste serverreden van de bewust inactieve lokale capture via de echte UI zichtbaar wordt en buiten de expliciete diagnostische query ontbreekt. Zij bewijst niet de onderliggende oorzaak van de eerdere productie-3f3 consentweigering, noch dat de live foutcode al observeerbaar is.
