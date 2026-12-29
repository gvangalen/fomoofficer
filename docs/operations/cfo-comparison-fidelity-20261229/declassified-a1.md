# A1 — gedeclassificeerd bron- en antwoordbewijs

Bronronde: gewone LIVE12 op exact `c71217e306135a311430885b06a1e31f0d2d00eb`, eenmaal uitgevoerd. Dit is een beperkte diagnose van A1; de terminale QA-score blijft 47 PASS / 1 FAIL.

## Exacte vraag

> Ik heb een AAPL-plan en een BTC/EUR-plan opgeslagen. Welke verschillen in hun voorwaarden zijn voor mij relevant? Lees alleen.

## Relevante eigenaar-READ

Main koos `get_saved_setup_inventory`. Het model kreeg afzonderlijk de opgeslagen AAPL-setup en twee BTC/EUR-alternatieven. De noodzakelijke getypeerde velden uit het eigenaargebonden inventarisresultaat zijn:

| Setuprol | `timeframe` | `setup_type` | Relevante band |
| --- | --- | --- | --- |
| AAPL scorebandplan | `4H` | `trade` | benchmark `61–75` |
| BTC/EUR scorebandconcept | `4H` | `trade` | benchmark `61–75` |
| Afzonderlijke BTC/EUR dagkooptest | `1D` | `dca` | geen scorefilter |

Dit zijn drie verschillende opgeslagen setups. De twee plannen die de antwoordzin expliciet als scorebandvergelijking noemt, hebben dus **beide `timeframe=4H`**. De BTC/EUR dagkooptest heeft wél een ander tijdsframe, `1D`, en blijft een afzonderlijk alternatief.

## Exacte relevante zinnen uit het oorspronkelijke Main-antwoord

> AAPL long — benchmark 61–75 | Paper: een 4H-trade. De benchmark moet 61–75 zijn.

> BTC/EUR 61–75 | Paper handmatig concept: een 4H-trade met dezelfde benchmarkband, 61–75, en een vast strategiebedrag van €10.

> Praktisch relevant: het AAPL-plan en het BTC/EUR-concept delen de scoreband, maar niet de markt, het tijdsframe, het bedrag of de botkoppeling.

De derde zin spreekt de eerste twee en de getypeerde `timeframe`-velden tegen. Deze fout staat al in de oorspronkelijke finale SDK-tekst en is bytegelijk in server exchange en terminale projectie; de gewone browser toonde dezelfde strekking. Eerste bewezen afwijking: inhoudelijke vergelijking, S3. De eigenaar-READ leverde de juiste velden; dit is geen bewezen bronuitval of latere antwoordwijziging.

## Grens van de diagnose

Het antwoord noemt de 1D-dagkooptest elders correct als tweede BTC/EUR-alternatief. Dat Main bij de slotvergelijking de 1D-variant met het 4H-scorebandconcept heeft verwisseld, is een **mogelijke verklaring, geen geobserveerde modelreden**. De geobserveerde fout is uitsluitend de onjuiste uitspraak dat de expliciet genoemde twee scorebandplannen verschillende tijdsframes hebben. Geen verborgen modelredenering of extra productiecontrole is gebruikt.
