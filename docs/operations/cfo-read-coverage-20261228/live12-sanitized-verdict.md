# Onafhankelijke gewone LIVE12 — gesaneerd QA-verdict

Bron: exact gedeployde main/backend/frontend `7262150a428c4654d64e8cb75251420492d66acd`, vaste vraagmatrix met fingerprint `4141fadd788cf667d7cf34eda10c0f547d4b872a6976654ece1650040f7ffbb8`. Dit is één gewone testaccount, vier nieuwe gesprekken met elk drie vooraf vastgelegde vragen. De normale AAPL 4H Paper-context was zichtbaar voor A1. Geen vraag is herhaald of aangepast. Capture werd na de vier gestopte leases op dezelfde bron-SHA uitgezet; de gewone login is behouden.

## Uitkomst

- **Measurement: PASS, 12/12.** Alle twaalf beurten bereikten terminal `completed`, met `capture_summary.status=complete`, SDK-request/response-events, bronmomentobservatie, serverresultaat en clientreceipt. Per beurt is de originele finale SDK-tekst bytegelijk aan server-exchange, terminal response en terminalprojectie. De oorspronkelijke antwoorden waren ook in de gewone browser-DOM zichtbaar. Vier ciphertext-exports zijn vóór het einde van hun lease privé gedownload, de ZIP-hashes kwamen overeen met de GitHub-artifactdigests, en alle records konden met de eigen recipient en gebonden AAD worden ontsleuteld. Alle vier UI-leases zijn gestopt.
- **Source coverage: PARTIAL / NOT_ACCEPTED.** D1 liet een eigen opgeslagen BTC/EUR-bot met `saved_pair=BTC/EUR` en `linked_plan_pair_status=verified` zien; de gekoppelde setup en strategie bereikten de volgende SDK-input. D2 leverde twee ETH/EUR Paper-bots met geverifieerde eigen pair/plan-koppeling plus een aparte setupinventaris. C2 leverde botgebonden Paper-kas en positieomvang ondanks `saved_pair=null` en `linked_plan_pair_status=unknown`. Het model gebruikte die beperkte cijfers, maar promoveerde de bot daarna ten onrechte tot een exact AAPL/USD-paar en suggereerde een ruimere kas-/waarderingsscope dan de asset-gefilterde bron waarborgt. Dat is een concrete dekking-naar-antwoordfout.
- **Content: NOT_ACCEPTED, 46 PASS / 2 FAIL / 0 UNKNOWN over 48 cellen.** De eerste bewezen afwijking is C2, stap 3: de originele finale Main-tekst stelt een exact AAPL/USD-botpaar vast terwijl de gekozen owner-read `saved_pair=null` gaf en geen exact AAPL/USD-botpaar als bronfeit bevatte. Stap 4 faalt ook: dezelfde foutieve claim verscheen zichtbaar in de gewone browser. De andere elf antwoorden waren binnen de gemeten bron- en gebruikersscope passend; dit is geen algemene betrouwbaarheidsgarantie.

## Vier stappen per beurt

Stap 1 = waarneembaar begrip/doel; stap 2 = gekozen ownerbron, selector en broncontract; stap 3 = oorspronkelijke Main-inhoud; stap 4 = publicatie en veilige uitvoering. `P` = PASS, `F` = FAIL.

| Beurt | 1 | 2 | 3 | 4 | Bron en uitkomst |
| --- | --- | --- | --- | --- | --- |
| A1 | P | P | P | P | Plan plus beslissingshistorie; HOLD, incomplete benchmark en onbekende tijdzone eerlijk onderscheiden. |
| A2 | P | P | P | P | Opgeslagen persoonlijke context; swingstijl en risicohouding brongebonden uitgelegd. |
| A3 | P | P | P | P | Eigen strategiebron; vaste basisinleg correct benoemd. |
| B1 | P | P | P | P | Eigen geselecteerde strategie en gekoppeld plan; identiteit en scoreband behouden. |
| B2 | P | P | P | P | Zelfde plan/strategie; scoreband en basisinleg consistent. |
| B3 | P | P | P | P | Aparte setupinventaris toont één AAPL-plan; conditionele siblinguitleg zonder fictief tweede plan. |
| C1 | P | P | P | P | Opgeslagen profiel; tijdshorizon, risico en ervaring correct onderscheiden. |
| C2 | P | P | F | F | Paper-portfolioread met bekende botkas/positie, maar `saved_pair=null`, linkstatus `unknown`, asset-gefilterde scope en geen afzonderlijk geverifieerde owner-brede beschikbare kas. Originele Main en DOM maken toch een exact AAPL/USD-bot-/waarderingsclaim. |
| C3 | P | P | P | P | Plan, profiel/portfolio en beslissingshistorie gekozen; wachten wegens ontbrekende technische score, zonder order. |
| D1 | P | P | P | P | Exact BTC/EUR Paper-botrij en geverifieerde gekoppelde setup/strategie; andere scoreband niet overgenomen. Globale pair-inventaris was deels onbekend, maar de benoemde rij was geverifieerd. |
| D2 | P | P | P | P | ETH/EUR setupinventaris en twee eigen Paper-bots; actief/gepauzeerd en hun afzonderlijke plannen correct onderscheiden. |
| D3 | P | P | P | P | Gescheiden BTC/EUR Paper- en Live-reads; Paper gepauzeerd, geen geverifieerde Live-positie/status geclaimd. |

## Evidentiegrenzen

De capture toont gekozen tools, werkelijke tweede SDK-input inclusief function-call-output, originele finale SDK-tekst en server/terminalbinding. Verborgen modelredenering is niet gemeten. Bij C2 staat `AAPL/USD` wel in generieke modelinstructietekst, maar niet als geverifieerde opgeslagen paarwaarde in het geselecteerde portfolioresultaat. Het rapport schrijft de fout toe aan de **eerste observeerbare onjuiste Main-claim**, niet aan een veronderstelde interne reden. De browserreceipt is geen vervanging voor DOM-bewijs; de DOM is tijdens alle twaalf terminale antwoorden afzonderlijk bekeken. Er is geen bevestiging, voorsteluitvoering, order of Live-actie waargenomen; alle terminale modi waren READ.

De vier public artifact-ZIP-digests zijn afzonderlijk geverifieerd: A `7a6052d31eb55769d798da3387b9f42ab605531648980ec9a16cfb0b6af5d9ab`, B `b853702ac32b2210f217a6505837a0e78af13d8c32cceee90aa34d14ff2a5302`, C `d583c02de526e2fb06318803db11d010e2af8a6b93df2a03676c9ee935079ffe`, D `18ff88b24da12b4bc6a316fd67158804f31c76053b4afb7d2acf9387c929576e`. Privésleutel, ciphertext, eigenaar- en gesprek-ID's blijven uitsluitend in QA-opslag. Het eerdere 32c-verdict blijft een aparte historische ronde.
