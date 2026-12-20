# Architecture review — 242c3cf28aad4c7187b614f81b81e3463a7df670

## Scope en basis

Read-only review van de schone commit `242c3cf28aad4c7187b614f81b81e3463a7df670` tegenover `5c1353a184cfed467f6277f977b65e68a13fb075` in `cfo-factual-pair-turn`. Ik las de delta in `finn_v2_source_moment_partial.py`, de bestaande `_minimal_read_answer`-volgorde en de gerichte regressies. Geen productwijzigingen, gedeelde runtime, database, provider, protected QA of productieproef. De gemelde Build-tests en lokale replay zijn niet mijn meting.

## Oordeel: scoped source clearance

De nieuwe `_covered_factual_score_fields` is een **veldendekkingsgrens**, geen tweede intent- of adviesroute. `factual_score_read_pairs` blijft eerst de read-only bedoeling, positieve marktparen, directe uitsluitingen en coherente actuele scorebronnen bewijzen. Alleen als de vraag volledig consumeerbaar is als benchmarkwaarde, oudste indicatorbron of beschikbaarheid, kan een ongevraagde modelbijzin over een plan of scoreband de bestaande actuele `render_source_moment_partial` activeren. Dat gebeurt vóór de latere previous-plan-/scoreconditionpaden die bij de gemeten SOL/USDT-vervolgvraag een onnodige planvraag opleverden. De tekst wordt nog steeds aan dezelfde source-, entity-, price-, amount-, currency- en turn-contractchecks onderworpen; vorige planbanden worden geen actuele scorebron.

Het positieve vraaggrammaticaat weigert onbekende overgebleven woorden en getallen. De tests behouden de gewone route voor componentwaarden, scoreweging, indicatorwaarde, berekeningsverklaring, portfolio of prijs; een gebruikersplaceholder wordt niet als echt paar geconsumeerd. Meerdere positieve paren blijven gescheiden en het uitgesloten paar wordt niet teruggegeven. Een correct volledig modelantwoord zonder ongevraagde planclaim blijft op zijn bestaande pad. Ik zie in deze delta geen nieuwe tool, DB-read, eigenaarautoriteit, handelsactie of parallel adviesbrein.

## Grenzen en vervolg

De positieve grammatica is bewust smal: bijvoorbeeld een extra eigenaarwoord of een andere natuurlijke formulering kan buiten deze herstelroute vallen. Dit is een mogelijke UX-beperking, geen bronverzwakking; vergroot haar alleen met gemeten vragen en behoud volledige veldconsumptie. De patch maakt de helper niet tot een algemene bronclock-reparatie: de andere bestaande clockguards blijven nodig wanneer het model geen planbijzin toevoegt. QA moet de volledige inhoudsmatrix en live runtime zelfstandig beoordelen. Deze bronreview is geen runtimeacceptatie.
