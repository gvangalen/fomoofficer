# Onafhankelijke live UI3 QA — terminale pre-consent blokkade

**Scopeverdict: BLOCKED / UNTESTED.** Exacte release `32185f0db83076e3bdbe48ca9ebf2f7961e3463d`; geen van de drie vragen is verzonden, geen SDK/providerantwoord, geen lease-export of inhoudsbeoordeling. De eerdere lokale 322-kwaliteitsbevinding blijft afzonderlijk en wordt niet naar productie geëxtrapoleerd.

## Gemeten grens

1. Onafhankelijke TLS-verificatie: `/api/health` en `/build-info.json` elk HTTP 200 met exact release-SHA; backendstatus `ok`.
2. In de bestaande gewone browseraccount was autorisatieniveau `USER` en een gereserveerd `.example`-adres zichtbaar. De eigen AAPL Paper-bot, gekoppelde 4H-strategie en laatste zichtbare no-order-besluit waren op de botpagina geselecteerd. Dit bewijst de zichtbare UI-context, niet de server-side diagnostic eligibility of afwezigheid van een protected-account-exclusie.
3. Navigatie naar dezelfde botpagina met `cfo_diagnostic=1`; CFO-paneel geopend en `Nieuw gesprek` gekozen. De UI toonde een leeg gesprek en de AAPL-assetcontext.
4. Eén klik op `Start privémeting van drie vragen` resulteerde in de zichtbare melding: **“PRIVÉMETING IS NIET BESCHIKBAAR.”** Er verscheen geen actieve meting of lease-referentie. Er is niet opnieuw geklikt.

## Grenzen en opruiming

- Exacte drie vragen: **0 verzonden / 0 beoordeeld**. Geen chatbericht, modelcall, feedbackklik, actie, order, botactivatie, voorkeur-/fixturewijziging of exportworkflow door QA.
- Geen diagnostische lease is zichtbaar gecreëerd; daarom geen lease om te stoppen en geen nieuwe SID om voor deze poging te herroepen. De bestaande, vooraf ingelogde normale browsersessie is niet door deze pre-consent proef nieuw uitgegeven. Het lege nieuwe gesprek bevat geen bericht; een server-side write-audit is niet uitgevoerd en wordt niet geclaimd.
- De UI bewijst niet waarom consent geweigerd werd. Activatiebinding, accountcohort, protected-exclusie, SID-toestand en serverfoutcode zijn **niet vast te stellen** uit deze toegestane observatie. Er is geen verborgen API, cookie of beschermde identiteit ingezien.
- Browseractiviteit is correct beëindigd; de bestaande gebruikerstab bleef open. Geen verdere poging, accountwissel of alternatieve route.

**Eerste bewezen afwijking:** de toestemmingsstap vóór vraag 1 meldt onbeschikbaarheid. Vierstappenstatus voor elk van de drie vragen: 1–4 **niet vast te stellen**, omdat geen vraag of antwoord tot stand kwam. Technisch capture/evidence **niet gestart**; geen coachingverdict mogelijk. De release blijft voor dit doel geblokkeerd totdat een nieuwe expliciet geverifieerde handoff beschikbaar is.

## Later read-only browserlogcontrole (geen nieuwe consent-aanroep)

De bestaande consolelog in dezelfde browsertab bevat een regel met tijdstip `2026-12-25T07:23:52.809Z`: `fetchAuth /api/assistant/v2/live-diagnostic/consent failed:` HTTP `403` met de vaste respons `{"detail":"Diagnostic session unavailable"}`. Deze timestamp komt uit het **logevent**, niet uit het moment waarop QA de log las. De oorspronkelijke officiële UI-klik was eerder; zonder request-ID of overeenkomstige tijdstempel is niet bewezen dat deze logregel bij die klik hoort. De eerdere officiële poging blijft daarom bij de zichtbare UI-uitkomst BLOCKED / UNTESTED en haar serverstatus blijft niet vast te stellen.

Voor het gelogde event lokaliseert deze vaste fout alleen een afwijzing in `_ordinary_sid` of de gecombineerde `session_active`-controle in `_owner`, vóór `start_lease`. `session_active` vereist zowel een passende actieve SID-rij als `eligible_owner`; de 403 onderscheidt geen verlopen of ingetrokken sessie, ontbrekende SID, cohort-/activatiegrens of overige eligibiliteitsreden. Er zijn geen headers, tokens, cookies, eigenaar-ID's, nieuwe requests of beschermde gegevens gebruikt.
