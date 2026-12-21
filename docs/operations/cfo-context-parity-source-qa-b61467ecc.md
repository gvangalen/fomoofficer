# Onafhankelijke exacte bron-QA — b61467ecc

**NO_BLOCKER_SOURCE** voor schone pin `b61467eccd610edbaa16ded5794d7c81556da92a` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-selected-bot-source/fomoofficer`, tegen bevroren 4408. Dit is alleen lokale bron- en test-QA, geen provider100-, content-, transport-, deploy- of liveacceptatie. Geen productbron, provider, HTTP, DB, protected fixture of productie gewijzigd.

## Eerdere meerbotfout

De 4408-tegenproef slaagt nu op het gehele eindantwoord. Met één eigen AAPL/USD setup, strategy 12050 (USD-basis $10), Paper-bot 7953 én coherente tweede eigen Paper-bot 7954 op dezelfde strategy in een **afzonderlijke** voltooide `read_linked_bot`-call en in complete inventory, geeft de expliciete vraag `Wat is de AAPL/USD-koers en mijn basisbedrag van mijn Paper-bot 7953? Lees alleen.` `completed` met koers **$80**, basis **$10** en **bot 7953**. Bot 7954 komt niet in het antwoord. Een onbenoemde vraag gebruikt de eenduidige strategy en verzint geen botselectie. De nieuwe test doorloopt ook twee echte `FinnResponsesReadExecutor`-calls met selectorbot 7953/7954 voordat de finalizer de samengevoegde trace beoordeelt.

De projectie filtert na de expliciete selectie opnieuw op de gevraagde bot-ID, en de USD-basisverifier vergelijkt herhaalde bronrijen voor diezelfde bot. Een conflict binnen bot 7953, een onjuiste strategyrelatie in inventory, onbekende Paper/Live-status of een onbekende bot-ID blijft zonder `completed`; een andere coherente eigen bot geldt niet als conflict met de gekozen actor. De eerdere onbenoemde meerdere-strategieën-ambiguïteit blijft fail-closed.

## Overgeërfde grenzen

De eerder herstelde historische koersgrens blijft in de gerichte tests en eigen bronproef behouden: een `stale/stale` maar voltooide AAPL/USD-waarneming op exact de gevraagde lokale dag krijgt een gedateerd CET-antwoord; huidige koers eist nog verse bron, verkeerde dag/uur, ontbrekende of tegenstrijdige bron niet. Koers en basisbedrag blijven twee afzonderlijk bewezen geldrollen. De eenvoudige actuele koers gebruikt het marktprijsveld en niet een gelijk USD-strategiebedrag. Het volledige vraagbereik blijft bewaakt voor een extra stop/planfeit; een vraag voor twee feiten wordt niet met één feit als volledig gemarkeerd. Eerdere actor, pair, mode, owner, levelvaluta, EUR-basis/USD-prijs en rawnaamnegatieven zijn in de relevante tests groen.

## Meting en grens

Exact HEAD en schone status bevestigd; 4408→b614-diff in botselectie, USD-basisverifier en tests gelezen. Vier gerichte backendmodules (`test_cfo_usd_strategy_source_scope.py`, `test_finn_plan_price_answer.py`, `test_cfo_context_parity_repair.py`, `test_cfo_provider100_five_repairs.py`): **160 passed**. Eigen publieke in-memory eindantwoordproef voor expliciete bot, generieke strategy en gedateerde koers slaagt. Geen volledige backend-, worker-, provider100-, polling/SSE- of livecontrole door deze QA. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn niet gewijzigd.
