# Architecture review — b1aecc619332cf4c830b8c4d30fdd0d7471fb4f7

## Scope en basis

Read-only review van de schone commit `b1aecc619332cf4c830b8c4d30fdd0d7471fb4f7` tegenover `242c3cf28aad4c7187b614f81b81e3463a7df670` in `cfo-factual-field-relations`. Ik las de deltacode en de relatie-/regressietests. Geen productwijzigingen, gedeelde runtime, database, provider, protected QA of productieproef. De gemelde 2694 Build-tests zijn niet mijn meting.

## Oordeel: scoped source clearance

De fout uit de vorige veldendekking is structureel opgelost binnen dezelfde feitelijke scoremodule. `_covered_factual_score_fields` accepteert nu een **volledige gecoördineerde vraag** naar zelfstandige velden, zoals benchmarkscore **en** oudste indicatorbron, inclusief één of twee expliciete handelsparen. De relatie ‘score **van** de oudste indicatorbron’ wordt apart als `oldest_indicator_score` herkend en niet als benchmarkwaarde plus bronmoment geïnterpreteerd. `factual_score_read_pairs` vereist dat de gevraagde velden door de bestaande bronrenderer worden gedekt; anders levert het geen scorepaarcontract op. Ook `render_source_moment_partial` past dezelfde veldgrens toe, zodat een latere generieke source fallback de afzonderlijke indicatorscore niet alsnog tot benchmarkscore kan versmallen.

De negatieve markt in een correctie blijft negatief: de parser normaliseert alleen een expliciete `niet <paar>`-correctie, terwijl de bestaande positieve/uitgesloten-paarselectie de uiteindelijke bronbinding bewijst. Onbekende extra woorden, componentwaarden, scorewegingen, berekeningsverklaringen en placeholders worden niet als gedekte feiten weggewerkt. De nieuw toegevoegde controllerverduidelijking verschijnt pas wanneer bronverificatie voor de relationele indicatorscore faalt; zij kent geen nieuwe indicatorwaarde toe. De bestaande source-, entity-, time-, amount- en turn-contractchecks blijven gelden voor een uitgeleverd antwoord.

## Grenzen en vervolg

Dit is een begrensde veldgrammatica, geen universele semantische parser. De aparte indicatorscorevraag blijft op de normale antwoordroute; deze delta bewijst niet dat ieder modelantwoord daar inhoudelijk goed is. Ik vond geen nieuwe tool, DB-bron, eigenaar- of actieautoriteit, en geen parallel adviesbrein. QA moet de volledige inhoudsmatrix en live runtime zelfstandig beoordelen; dit source-oordeel is geen releaseacceptatie.
