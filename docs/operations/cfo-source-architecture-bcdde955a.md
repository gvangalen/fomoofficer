# Architecture review — bcdde955aa3c8408f5904c4a2fe0a27ffcd51148

## Scope en basis

Read-only review van de schone commit `bcdde955aa3c8408f5904c4a2fe0a27ffcd51148` tegenover `015e2549c480e097ce869677c74006dc124ce39d` in `cfo-execution-size-scope`. Alleen de bestaande `fixed_execution_amount_scope_gap`, bijbehorende regressies en documentatie veranderden. Ik deed geen productwijzigingen, tests, gedeelde runtime, database, provider, protected QA of productieproef. De gemelde 2614 tests zijn Build-evidence.

## Oordeel: scoped source clearance

De guard leest uitsluitend een positief opgeslagen `base_amount` van een voltooide `read_linked_strategy` met `execution_mode='fixed'`. Hij controleert vervolgens of antwoordtekst uit dat bedrag per uitvoering een algemene regel voor extra aankopen afleidt. Daardoor is de check brongebonden en blijft hij op de bestaande antwoordverificatie- en bronherstelroute; hij creëert geen handelsregel, toolcall of actiebevoegdheid.

De nieuwe relatiecontrole dekt de vijf gemeten volgorde- en formuleringvarianten zonder één specifieke modal of verbindingswoord als autoriteit te gebruiken. Afzonderlijke uitzonderingen blijven begrensd: een onafhankelijke score-/koopdagvoorwaarde, ontkenning van een verbod, een beschrijving van hetzelfde bedrag per uitvoering, of een concrete bedragvergelijking die bij precies één gelezen vast bedrag klopt. Een concrete `€10`-aankoop die ondanks gelijk bedrag ‘verboden’ of ‘afwijkend’ wordt genoemd, krijgt geen vrijstelling. Een ontkenning in een eerste zinsdeel kan een latere tegengestelde claim niet afdekken. Meerdere gelezen vaste bedragen geven geen unieke vergelijking en dus geen vrijstelling.

## Grenzen en vervolg

Dit is een begrensde tekstclaimcontrole, geen algemene semantische garantie voor alle Nederlandse, Engelse of Duitse parafrases. Ik vond in deze delta geen nieuwe bronautoriteit, eigenaarverruiming, opslagcontract, adviesroute of actiepad. QA moet de inhoud van de volledige provider- en live matrix zelfstandig beoordelen; deze source review is geen runtimeacceptatie.
