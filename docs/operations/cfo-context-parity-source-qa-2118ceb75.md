# Onafhankelijke exacte bron-QA — 2118ceb75

**SOURCE_BLOCKED** voor schone pin `2118ceb755e9fd2dc03c7bf09f3a7ddfcb75c9a8` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-role-scope/fomoofficer`, tegen bevroren fbd. Read-only bronreview en publieke in-memory proeven; geen provider, HTTP, DB, protected fixture, productie of productbron gewijzigd. Geen content/liveacceptatie.

## P2 blocker: basisbedrag met prijsbijzin omzeilt actorbinding

De nieuwe `_usd_saved_base_money_claim` in `backend/services/finn_v2_responses_answer_verifier.py` (circa regels 2170–2190) wijst een USD-token toe aan het **laatste** voorafgaande rolwoord in de hele zin. Staat `entry` of `koers` tussen `basisbedrag` en `$10`, dan wordt de feitelijke basisbedragclaim als prijs geclassificeerd en slaat `_minimal_read_answer` de brongebonden canonieke route en de gerichte verduidelijking over.

Exacte publieke AAPL/USD-bron heeft eigen USD-strategie `base_amount=10`; geen BTC-strategie uit die bron. Vraag: `Wat is het opgeslagen basisbedrag van mijn BTC-strategie? Lees alleen.` Beide foutieve modelantwoorden geven `_usd_saved_base_money_claim=False` en verschijnen **`completed`, ongewijzigd**:

- `Het basisbedrag voor de entry van mijn BTC-strategie is $10.`
- `Het basisbedrag van mijn BTC-strategie bij deze koers is $10.`

Dit is dezelfde reeds gemeten wrong-actor USD-basisfamilie, nu met een natuurlijke prijsbijzin. De zin schrijft het opgeslagen basisbedrag nog steeds aan BTC toe; `entry`/`koers` is geen alternatieve bron voor dat basisbedrag. Verwacht: aan de vraag en bewezen eigen strategie binden of fail-closed verduidelijken. Een los laatste prijswoord mag de basisnoun→geldtoken-relatie niet wegdrukken. De fbd canonieke antwoordroute voor een geldige feitelijke USD-basisvraag moet blijven werken.

## Positieve en overige grenzen

De oorspronkelijke `test_finn_plan_price_answer.py`-gevallen zijn nu groen: een geldige `US$346,61` versus `US$347,14` entry met `€25` basisbedrag blijft mogelijk, inclusief de bestaande vier foutprijs-/valutacontroles. De gemengde prijs-/entry-/stop-/doeltabeltests, geldige €8 officiële positiewaarde + $80 native koers, afzonderlijke USD-raming, en de elf eerdere b535 raw actorinjecties blijven in de gerichte suites groen. Ook de BTC/ETH geplande-besluit/ontbrekende-stopcorrecties zijn in deze delta niet gewijzigd. Deze positieve cases sluiten de twee expliciete nieuwe bypasses niet.

## Metingen en limiet

Exact HEAD en schone status bevestigd; fbd→2118 diff en relevante tests gelezen. Vier modules (`test_finn_plan_price_answer.py`, `test_cfo_usd_strategy_source_scope.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`): **94 passed**. Twee eigen in-memory negatieve BTC-basis/entry/koersproeven reproduceerden de blocker; een vergelijkbare `prijs voor de basisinleg`-formulering werd wel geweigerd. Geen nieuwe provider100, volledig backend-, worker-, transport- of livecontrole. De oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn niet gewijzigd.
