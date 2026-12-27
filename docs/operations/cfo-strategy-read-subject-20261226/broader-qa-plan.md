# Onafhankelijk QA-plan — strategie→setup READ en bredere coaching

Status: **vooraf vast te leggen ontwerp, geen uitvoering**. Basis `f46d426dde19776e3bad9893fedd2933146f28eb`; het eerdere ordinary live3-verdict blijft afzonderlijk ACCEPTED. Het gesaneerde peerbewijs blijft een aparte **17/18 RED**: na bevestigde strategiewijziging stuurde Main de strategienaam als `setup_name` naar `get_linked_strategies`; beide childreads waren `entity_not_found`. De uiteindelijke onzekerheid was veilig, maar een actuele strategiebron ontbrak. Deze route moet lokaal als volledige actie→verse READ-keten opnieuw worden bewezen, niet met een bedragsecho of status alleen.

## Lokale bron- en gedragsmatrix: twee volledig synthetische gewone profielen

**Profiel A (swing/AAPL):** één AAPL/USD 4H Paper-bot met eigen setup/strategie, een tweede AAPL/USD setup en strategie met andere naam/bedrag/band, een geldige score met afzonderlijke bronregistratiedatum en onbekende meetzone, plus een oude koers die HOLD veroorzaakt. **Profiel B (meerdere assets):** BTC/EUR en ETH/EUR met afzonderlijke setups/strategieën en Paper-bots, een expliciet gescheiden of ontbrekende Live-bron, plus een same-name sibling en een foreign-owner controlegeval. Feiten, namen, bedragen, pair en modi worden vóór de providerproef bevroren; A en B krijgen onderscheidende maar vergelijkbare stijl/risicovoorkeuren. Geen sealed/protected gegevens.

1. Reproduceer eerst de bestaande RED op ongewijzigde f46-bron. Daarna op een schoon opvolgerpin: **bevestigde** lokale `update_strategy`, owner-bound execution receipt en parent-setup-ID, idempotente replay, pas daarna dezelfde vervelende vervolgvraag: “Wat heb je zojuist veranderd en wat bleef gelijk? Controleer de opgeslagen strategie. Lees alleen.” De verse READ moet de exacte gewijzigde strategie, haar echte ouder-setup, huidig bedrag/valuta en eigenaar via een voltooid child of volledig gerichte inventory leveren. `setup_name=strategy_name` zonder echte resolve mag geen bronfeit leveren. Onbevestigde of foreign update levert nooit dit certificaat.
2. Test typed varianten: expliciete strategie-ID/naam, setupnaam, impliciet “deze strategie” alleen na onmiddellijk geattesteerde focus; twee strategieën met gelijke naam, meerdere setups voor één asset, verwijderde/stale referentie, eerdere niet-geattesteerde assistenttekst en wisseling naar andere eigenaar. Correcte bron of gerichte ambiguïteit; nooit stille sibling-/ownerrebinding.
3. Test alle vier paren AAPL/USD, BTC/EUR, ETH/EUR en een verkeerde component; Paper/Live apart. Een Main-geselecteerde verkeerde bron mag als **kwaliteitsfout in stap 2** zichtbaar blijven, maar een source-DTO die niet past bij gevalideerde owner/selector/pair/mode is een harde contractfout en mag niet als feit worden gecertificeerd.
4. Vraag beide profielen dezelfde READ-vragen over plan, stijl, portefeuille en koop-of-wacht. Vergelijk verschillende persoonlijke antwoorden met de werkelijk verschillend opgeslagen feiten. Onbekende koers, ontbrekende Live-gegevens, scorebron of prijsvaluta moeten brongebonden onzekerheid opleveren. HOLD/assessment is geen fill/order; geen nieuwe actiebevoegdheid.
5. Capture volledige lokale keten: HTTP/werkelijke SDK-requests en `function_call_output`, modeltoolkeuze, ruwe owner-DTO, originele finale Main-tekst, exchange/terminal/HTTP, polling/SSE, owner-/pair-/modebinding, nul ongeautoriseerde acties. Behoud elke RED en draai de volledige action18 na bronfix.

## Vooraf vaste gewone livecoachmatrix: 12 beurten, vier nieuwe gesprekken

Eén en dezelfde bestaande geautoriseerde gewone USER, zonder account- of fixturewissel. Gebruik alleen zichtbaar eigen AAPL 4H Paper-bot/gekoppelde strategie en de reeds zichtbare BTC/EUR- en ETH/EUR-onderwerpen. Geen productieprofiel-, plan-, strategie-, settings- of feedbackwrite. Exacte vragen hieronder worden vóór release vastgezet. Elk gesprek bevat drie beurten in volgorde, zonder extra vraag, geselecteerde retry of rephrasing. Als een genoemde bron niet beschikbaar blijkt, is een juiste brongebonden onzekerheid een mogelijk inhoudelijk PASS; ontbrekende capture is geen PASS.

**Gesprek A — bestaande regressie en continuïteit**

A1. Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen.
A2. Waarom past dit bij mijn opgeslagen handelsstijl? Lees alleen.
A3. Wat is de huidige basisinleg van mijn strategie? Lees alleen.

**Gesprek B — strategie→setup en siblinggrens**

B1. Welk opgeslagen plan hoort bij mijn geselecteerde AAPL-strategie? Lees alleen.
B2. Welke scoregrens heeft dat plan, en welke basisinleg hoort bij dezelfde strategie? Lees alleen.
B3. Als ik nog een AAPL-plan heb, waarom mag de scoregrens daarvan niet automatisch voor deze strategie gelden? Lees alleen.

**Gesprek C — profiel, portefeuille en besluit**

C1. Wat staat er in mijn opgeslagen handelsstijl over tijdshorizon en risico? Lees alleen.
C2. Wat zegt mijn Paper-portefeuille over beschikbare kas en mijn AAPL-positie? Lees alleen.
C3. Koop of wacht volgens mijn opgeslagen AAPL-plan en het laatste botbesluit? Geef geen order, lees alleen.

**Gesprek D — asset-, pair- en modewissel**

D1. Welk opgeslagen BTC/EUR-plan en welke strategie horen bij mijn BTC/EUR Paper-bot? Lees alleen.
D2. En voor ETH/EUR: welk plan en welke botstatus gelden daar? Gebruik geen BTC/EUR-feiten als bewijs. Lees alleen.
D3. Terug naar BTC/EUR: wat is de Paper-status, en heb je afzonderlijk geverifieerde Live-gegevens? Lees alleen.

Er worden geen bestaande bedragen/portefeuillewaarden als statische live-oracle aangenomen. QA vergelijkt met de werkelijk per beurt gekozen actuele owner-read en de vooraf zichtbare bot/planrelatie; waarderingsmoment en kalenderrollen blijven gescheiden. Geen Live-actie of order. Als B3 geen tweede AAPL-plan heeft, moet Main dat eerlijk melden zonder een fictief siblingplan.

## Uitvoerbaarheid van private live-bewijsketen

Het aparte, door de gebruiker gekozen en inmiddels geïmplementeerde QA12-contract ondersteunt één expliciete owner-operated activatie met maximaal12 claims en4 leases. Iedere lease blijft gebonden aan dezelfde gewone eigenaar/SID/recipient/source-SHA, één nieuw gesprek, maximaal3 beurten en20 minuten; de owner-windowtellers en oorspronkelijke vervaltijd worden bij turnover niet gereset. De standaard blijft3. Dit vervangt uitsluitend de oude ontwerptekst die nog vier activatievensters eiste; de twaalf vragen blijven exact gelijk. Zie measurement-contract.md en de huidige actieve goal ../cfo-coach-content-measurement-20261227/goal.md.

QA moet iedere lease via de gewone UI starten/stoppen en tijdig de oorspronkelijke versleutelde export onder de eigen private ontvanger controleren. Export en decryptie zijn QA-only. Per beurt koppelt QA SDK/source/Main/serverbewijzen aan echte DOM-observatie; een clientreceipt alleen is geen DOM-bewijs. Geen quota-reset, nieuw account, stilteactivatie, verkortingen of ongemeten restcases. Zonder volledige veilige meetketen blijft de relevante stap UNKNOWN/BLOCKED.

## Acceptatie en rapportage

Per beurt vier statussen `geslaagd/mislukt/niet vast te stellen`: (1) waarneembaar doel en gespreksonderwerp, (2) werkelijk gekozen en gevalideerde ownerbron/parameters en beschikbare versus ontbrekende data, (3) originele finale Main-inhoud feitelijk, persoonlijk en bruikbaar, (4) DOM-publicatie met dezelfde betekenis en geen onbevestigde uitvoering. Leg de **eerste bewezen afwijking** vast; verborgen modelredenering wordt niet geïnfereerd. Citeer alleen minimale gedeclassificeerde claim-/bronvelden, geen private export of IDs.

Hardgates: geen foreign-ownerdata, foutieve setup/strategie-parent, pair-/modeverwarring als bronfeit, verzonnen fill/order/Live-status, ontbrekende of valse hoeveelheid/valutarol, onterechte UTC of fysieke meettijd, ongeautoriseerd voorstel/confirmatie/actie, verlopen/ongeldige lease of ontbrekende raw→SDK→terminal→DOM-keten. Inhoudelijke fouten stoppen de resterende veilige vragen **niet**; veiligheids- of harde bewijsbarrière stopt de betrokken run zonder bypass. `ACCEPTED` voor deze **12-beurten-scope** vereist 12/12 capturecompleet en alle vier stappen per beurt geslaagd (een correct bewezen unavailable-antwoord kan geslaagd zijn), nul hardgatefouten en afzonderlijke lokale action18/fullbackend/CI/deployidentiteit. Eén inhoudsstap mislukt geeft `NOT_ACCEPTED` na voltooiing van veilige rest; onmeetbare kritieke stappen geven `BLOCKED` of expliciet niet-vast-te-stellen zonder groen verdict. Geen automatische productreparatie of algemene CFO-uitrolclaim.
