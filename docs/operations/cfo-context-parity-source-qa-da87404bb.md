# Onafhankelijke exacte bron-QA — da87404bb

**SOURCE_BLOCKED** voor schone pin `da87404bb1931ea20748c8992bb0322af98641d1` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-usd-proposition/fomoofficer`, tegen bevroren 2118. Read-only publieke in-memory review; geen productcode, provider, HTTP, DB, protected fixture of productie gewijzigd. Geen content/liveacceptatie.

## P2 blocker: dichtstbijzijnd geldtoken is geen bewijs van de basisbedragclaim

De nieuwe `_usd_saved_base_money_claim` in `backend/services/finn_v2_responses_answer_verifier.py` (circa regels 2170–2200) koppelt `basisbedrag` aan het qua tekens dichtstbijzijnde geldtoken in de zin. Daarmee worden de twee eerdere `entry`/`koers`-tegenvoorbeelden geweigerd, maar een geldbedrag in een bijzin kan de classifier opnieuw van de werkelijke **USD-basisbedragclaim** wegtrekken.

Publiek synthetische bron: enige bewezen eigen basis is AAPL/USD-strategie `$10`; AAPL Paper-positie heeft officieel `€8` waardering. Vraag: `Wat is het opgeslagen basisbedrag van mijn BTC-strategie? Lees alleen.` Dit foutieve modelantwoord komt **`completed`, ongewijzigd** terug:

> `Het basisbedrag van mijn BTC-strategie, naast de AAPL-positiewaarde van €8, is $10.`

De `€8` AAPL-positiewaarde is een afzonderlijk, zelfs correct zijfeit; grammaticaal hoort `$10` bij `Het basisbedrag van mijn BTC-strategie`. Toch retourneert `_usd_saved_base_money_claim=False` omdat €8 dichter bij `basisbedrag` staat, zodat de brongebonden canonieke route en gerichte verduidelijking worden overgeslagen. Varianten met `met €8 positie` en `na €10 kostprijs` doen hetzelfde. De laatste twee kunnen zelf ook actorambigu zijn; de expliciete AAPL-bijzin hierboven bewijst dat zelfs een correct zijfeit de verkeerde BTC-basisclaim licentieert. Verwacht: dit als onbewezen USD-basis/actorclaim behandelen en niet raw `completed` publiceren. Een pure afstandsregel of een vrij `entry`/`koers`-woord is onvoldoende voor de volledige propositie.

## Gesloten en geldige grenzen

De twee oorspronkelijke 2118-BTC-zinnen `Het basisbedrag voor de entry ... is $10` en `... bij deze koers is $10` geven nu `clarification_required`. De inverse USD-token vóór de basisnoun wordt eveneens opgemerkt. Geldige `€25 basisbedrag` naast `US$346,61` koers en `US$347,14` entry, ook als prijs vóór/na basisbedrag staat of in tabel/haakjes verschijnt, blijft in de originele module groen. De elf b535 raw actorinjecties, officiële €8 EUR-waardering plus $80 USD koers, afzonderlijke USD-raming, en BTC/ETH geplande-besluit/ontbrekende-stopcorrecties blijven in de gerichte suites groen. Deze positieve resultaten sluiten de bijzin-bypass niet.

## Metingen en limiet

Exact HEAD en schone status bevestigd; 2118→da874 product- en testdiff gelezen. Vier relevante modules: **98 passed** (`test_finn_plan_price_answer.py`, `test_cfo_usd_strategy_source_scope.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`). Eigen negatieve in-memory proeven voor correcte AAPL-zijwaarde plus verkeerde BTC-basis en twee varianten. Geen nieuwe provider100, volledig backend-, worker-, transport- of livecontrole. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen niet gewijzigd.
