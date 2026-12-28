# Architecture review — 3b66d62e68782ea97e39aa32d55cb6831a9984e6

## Scope en basis

Read-only review van de schone commit `3b66d62e68782ea97e39aa32d55cb6831a9984e6` tegenover `bcdde955aa3c8408f5904c4a2fe0a27ffcd51148` in `cfo-amount-claim-scope`. Alleen de bestaande bedragguard, tests en documentatie veranderden. Ik deed geen productwijzigingen, tests, gedeelde runtime, database, provider, protected QA of productieproef. De gemelde 2622 Build-tests zijn niet mijn meting.

## Oordeel: NOT CLEARED

De zinsdeelreparatie is inhoudelijk goed begrensd: meerdere claims over extra aankopen krijgen geen gezamenlijke vrijstelling; de ontkenning moet de gehele goedaardige propositie vormen; een onafhankelijke score-/koopdagconditie dekt geen latere bedragregelclaim af. Dit blijft dezelfde antwoordverificatie en creëert geen handelsactie of nieuw bronpad.

**Blocker — concrete bedragvergelijking negeert de bronvaluta.** `fixed_execution_amount_scope_gap` bouwt `fixed_amounts` uit alleen `base_amount` op en laat de nieuwe `specific_amount`-uitzondering doorgaan zodra de twee antwoordgetallen numeriek passen (`finn_v2_coach_source_fallback.py:1913-1917,1991-2005`). De productie-adapter levert bij dit bedrag ook `currency='EUR'` (`finn_v2_tool_adapters/strategy_tool_adapter.py:63-64`). De uitzondering accepteert echter zowel `€` als `$` en `EUR`, `USD` of `USDT` zonder die valuta tegen de bron of elkaar af te zetten. Bij opgeslagen `10 EUR` kan de guard dus een zin in de vorm ‘Een extra aankoop van $15 wijkt af van het vaste bedrag $10 per uitvoering’ als bewezen vergelijking vrijstellen. De numeric proof is dan geen source proof. Andere postchecks zijn geen verifieerbare vervanging voor deze expliciete vrijstelling; ik claim niet dat ik een volledige controllerpass heb gemeten.

Een secundaire UX-beperking: de natuurlijke formulering ‘wijkt af van het vaste bedrag **van** €10’ matcht de uitzondering niet, omdat `specific_amount` onmiddellijk na `fixed.pattern` begint. Dat geeft een conservatieve afwijzing, geen onveilig vrijgeven.

## Gerichte vervolgstap

Bind beide genoemde bedragen aan dezelfde expliciet gelezen bronvaluta, inclusief het valutasymbool, en behoud de eis van één coherent vast bronbedrag. Als de bronvaluta of tekstvaluta ontbreekt, laat de specifieke vergelijking niet vrij. Test opgeslagen `10 EUR` met `€15/€10` (positief), `$15/$10`, `15 USD/10 USD` en gemengde valuta (negatief), plus het natuurlijke woord `van` vóór het bronbedrag. Daarna opnieuw source review en de gewone QA-/releasegates. Dit oordeel is geen algemene CFO-runtimeacceptatie.
