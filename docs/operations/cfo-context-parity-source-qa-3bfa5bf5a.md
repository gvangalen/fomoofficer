# Onafhankelijke exacte bron-QA — 3bfa5bf5a

**SOURCE_BLOCKED** voor schone pin `3bfa5bf5a7d2dbd3f19652aa588bb7430fd9d10b` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-quote-question-contract/fomoofficer`, tegen bevroren 11ddd. Alleen publieke in-memory proeven en aanwezige tests. Geen productbron, provider, HTTP, DB, protected fixture of productie gewijzigd. Geen content- of liveacceptatie.

## P2 blocker: historische bron wordt op actuele freshness afgewezen

De nieuwe `_historical_usd_quote_source_read` in `backend/fomoofficer-backend/backend/services/finn_v2_run_service.py` gebruikt `_current_usd_quote_source_read` als voorwaarde. Die vereist een **verse huidige** marktbron. Een opgeslagen waarneming op de precies gevraagde historische dag kan inmiddels voor de huidige koers `stale` zijn zonder als historisch feit ongeldig te worden.

Met de bestaande publieke AAPL/USD-trace: voltooide marktlezing, eigen instrument, prijs **$80**, `source_observed_at_utc` **20 december 2026 11:36:16 UTC**, vraag `Wat was de AAPL/USD-koers op 20 december 2026? Lees alleen.` en modeltekst `De AAPL/USD-koers is $80.`:

- `freshness=fresh`, `availability=available` → `completed`, correct met de waargenomen CET-klok.
- `freshness=stale`, `availability=stale`, verder dezelfde exacte prijs/bronklok → **`clarification_required/historical_quote_source_required`**, tekst stelt ten onrechte dat er geen bevestigde historische koers is.
- `freshness=unknown`, `availability=available`, met dezelfde exacte bronklok → eveneens `clarification_required`.

Dit is geen onrealistische handgemaakte status: `FinnV2ToolExecutionService.execute_tool` zet een succesvolle voltooide read met `freshness_status=stale` expliciet op `availability=stale` (circa regels 273–287), waarna `FinnResponsesReadExecutor` beide velden in het bewijs bewaart. De huidige koersroute moet vers blijven; de historisch gedateerde route moet eigen bronstatus, instrument, bedrag, klok en gevraagde lokale dag toetsen zonder current-freshness als historische geldigheid te gebruiken. Een echt ontbrekende, onbeschikbare of tegenstrijdige bron blijft uiteraard onbruikbaar.

## Herstelde 11ddd-grenzen en overige checks

De twee vorige eindantwoord-P2's zijn in de geteste vorm hersteld. De koers-en-basisvraag levert nu zowel de bewezen koers $80 als het eigen opgeslagen basisbedrag $10 (of €10 bij de EUR-strategie) uit één eenduidige ownerbron; ontbrekende parent/inventory of extra stopvraag kan niet als alleen koers voltooien. Een vraag voor 18 of 19 december wordt niet met de 20-december-waarneming voltooid. Exacte 20-december-waarneming wordt bij `fresh` met lokale CET-klok toegeschreven; Europe/Amsterdam en UTC onderscheiden de dag rond middernacht. Een gevraagd uur 23:00 of extra basis bij de historische vraag wordt niet als dag-only volledig verklaard. De eenvoudige actuele AAPL/USD-koers blijft canoniek $80 ondanks raw modelbedrag $10, en onbewezen USD-tokens vallen niet terug op strategy.base_amount. Bestaande EUR-basis/USD-prijs-gemengde antwoorden, actor-/pair-/valuta-/momentcontroles en canonieke USD-basisnegatieven blijven groen in de gerichte suite.

## Meting en limiet

Exact HEAD en schone status bevestigd; 11ddd→3bfa-diff in requestscope, historische/compound projecties, eindcontrole en tests gelezen. Vier gerichte backendmodules (`test_cfo_usd_strategy_source_scope.py`, `test_finn_plan_price_answer.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`): **140 passed**. De eigen stale-historisch-tegenproef hierboven faalt functioneel. Geen volledig backend-, worker-, provider100-, polling/SSE- of livecontrole. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn niet gewijzigd.
