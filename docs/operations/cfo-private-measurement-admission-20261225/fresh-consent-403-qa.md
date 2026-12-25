# Onafhankelijke live QA — toelating privémeting

**Verdict: BLOCKED / UNTESTED.** Exacte productieversie `32185f0db83076e3bdbe48ca9ebf2f7961e3463d`. Eén nieuwe normale UI-toestemmingspoging; 0/3 vragen, 0 inhoudsscores. Geen extra poging of alternatieve route.

## Identiteit en UI-context

- Onafhankelijke HTTPS-controle: backend `/api/health` en frontend `/build-info.json` elk HTTP 200, beide exact release-SHA; backend `ok` in `production`.
- De reeds ingelogde gewone USER-testaccount en zichtbare eigen AAPL Paper-bot met 4H-strategie waren op de botpagina aanwezig. Dit bewijst de zichtbare UI-context, niet afzonderlijk de server-side cohort- of SID-eligibiliteit.
- In een leeg nieuw CFO-gesprek met AAPL-context is `Start privémeting van drie vragen` exact één keer geklikt om `2026-12-25T07:28:30.473Z`.

## Gecorreleerde weigering

- Direct zichtbaar resultaat: `PRIVÉMETING IS NIET BESCHIKBAAR.` Geen actieve meting of lease-referentie getoond.
- Reeds door `fetchAuth` gelogde console-entry voor hetzelfde endpoint op `2026-12-25T07:28:31.318Z`: HTTP `403` met de vaste body `{"detail":"Diagnostic session unavailable"}`. De eerdere console-entry op `07:28:19.510Z` wordt **niet** aan deze klik toegeschreven. Geen headers, cookies, tokens, privé-ID's of request-body ingezien.
- Volgens de huidige publieke bron kan deze vaste 403 uit `_ordinary_sid` of uit `session_active` in `_owner` komen, vóór `start_lease`. `session_active` combineert de bestaande SID-rij met `eligible_owner`; dit bewijs onderscheidt geen verlopen/ingetrokken SID, ontbrekende SID, cohort-/activatiegrens of andere eligibiliteitsreden. Geen oorzaakclaim zonder extra meting.

## Reikwijdte en opruiming

- Geen vraag, modelcall, SDK-capture, terminalantwoord, feedback, actie, order, botactivatie, voorkeur-/fixturewijziging of export door QA. De drie vierstappenbeoordelingen zijn elk 1–4 **niet vast te stellen**.
- Geen lease is zichtbaar gecreëerd; geen lease-stop of nieuw uitgegeven SID nodig voor deze poging. De vooraf bestaande browsersessie bleef bestaan. Een server-side write-audit is niet uitgevoerd en wordt niet geclaimd.
- De browseractiviteit is correct beëindigd. De eerdere BLOCKED-poging en lokale inhoudsresultaten blijven afzonderlijk behouden. Herstel en nieuwe liveproef vereisen een nieuwe exacte bron-/releasehandoff.
