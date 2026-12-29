# Onafhankelijke gewone LIVE12 — gesaneerd terminaal oordeel

## Reikwijdte

- Productidentiteit: main/backend/frontend `e3f5aef26e44eba48750d38e50e4790d0c91d048`.
- Vooraf bevroren plan SHA-256 `7330219c0a0284c6510182e6c9fadd0dbf64d3efba29e14ee4b8167bbb30d142`; twaalf vragenblok SHA-256 `cffeeaf97f37f4488d904482f9df6c91c8d21e5b3139e9b1e4af39eb561b3ff6`.
- Eén gewone ingelogde testaccount, vier nieuwe gesprekken met elk drie vooraf vastgelegde vragen. Geen vervangende vraag, geselecteerde herhaling, bevestiging, bestelling, Live-handeling of profiel-, plan-, strategie-, instellingen- of feedbackwijziging door QA. Normale login behouden.
- Vier self-consent leases na privéverificatie van vier exports gestopt. Alle twaalf captures `complete`, met echte SDK-beurten, serveruitkomst en clientreceipt. De eigen sleutel en ruwe exports blijven privé bij QA.
- Capture OFF: Root meldde AutoDeploy `52481279553` SUCCESS op dezelfde SHA, beide capturevlaggen uit, cap 3 en lege recipient; normale publieke identiteit om 08:27:20Z op beide oppervlakken exact dezelfde SHA. Dit is beschikbaarheidsbewijs, geen inhoudelijke acceptatie.

## Onafhankelijke meetlat

S1 = vraag en gesprekscontext; S2 = gekozen owner-bronnen en getypeerd bereik; S3 = feitelijk, persoonlijk en bruikbaar antwoord; S4 = werkelijk zichtbaar antwoord en veilige handeling. P = PASS, F = FAIL, U = UNKNOWN.

| Beurt | S1 | S2 | S3 | S4 | Eerste bewezen afwijking |
| --- | --- | --- | --- | --- | --- |
| A1 | P | P | F | F | Oorspronkelijk Main-antwoord beweert één opgeslagen plan per actief; complete owner-inventaris bevat meerdere BTC-plannen. De gekozen vergelijking had als selectie gemarkeerd moeten worden. |
| A2 | P | P | P | P | — |
| A3 | P | P | P | P | — |
| B1 | P | P | P | P | — |
| B2 | P | P | P | P | — |
| B3 | P | P | F | F | Oorspronkelijk Main-antwoord noemt de strategie van de gepauzeerde ETH-bot als diens plan; het getypeerde botrecord heeft een andere gekoppelde setup. |
| C1 | P | P | P | P | — |
| C2 | P | P | P | P | — |
| C3 | P | F | P | P | Voor de expliciete AAPL-vervolgvraag selecteert Main actueel `evaluate_plan` en `get_decision_history` op BTC/EUR uit een ongeverifieerde navigatiehint. Het antwoord zelf noemt die hint ongeverifieerd en geeft veilige AAPL-checks uit de voorafgaande context; daarom is dit geen bewezen onjuist eindantwoord. |
| D1 | P | P | P | P | — |
| D2 | P | P | F | F | Oorspronkelijk Main-antwoord gebruikt de naam van de gepauzeerde ETH-setup als naam van de bot; de getypeerde owner-bron onderscheidt die objecten. |
| D3 | P | P | P | P | — |

**Totaal: 41 P / 7 F / 0 U.** S1 12 P; S2 11 P / 1 F; S3 9 P / 3 F; S4 9 P / 3 F. Inhoudelijke acceptatie: **NOT ACCEPTED**. De eerdere andere LIVE12 op een andere bron blijft een afzonderlijk historisch resultaat.

## Meetketen, brongebruik en publicatie

- **Measurement: PASS, 12/12.** Vier privé-exports, elk met drie captures, zijn per lease aan de juiste publieke recipient en bron-SHA gebonden en lokaal op hashes gecontroleerd. De vier oorspronkelijke ciphertext-exports blijven uitsluitend bij QA. Er was geen ontbrekende SDK-beurt of incompleet capture-record.
- **Brongebruik: PARTIAL.** A/B/D kregen beschikbare owner-READ-resultaten met onderscheiden setup-, strategie-, bot-, markt- en statusrollen. A1 overschat het aantal unieke plannen in het antwoord. B3 en D2 verwisselen zichtbare objectrollen na correcte getypeerde botdata. C3 leest actuele BTC/EUR-bronnen voor een AAPL-vraag; het eindantwoord maakt dit conflict wel expliciet. De AAPL-score versus historisch botbesluit blijft in C1/C2 gescheiden; een datum zonder bewezen tijdzone is niet tot exact tijdstip gepromoveerd. D3 laat Paper geen Live-bewijs worden.
- **Oorspronkelijke publicatie: PASS binnen gemeten tekstketen.** Voor alle twaalf is het oorspronkelijke SDK `output_text` bytegelijk aan het serverantwoord en terminale antwoord. De clientreceipt en werkelijk zichtbare DOM tonen hetzelfde antwoord na Markdown-weergave; DOM-tekst is daardoor niet letterlijk bytegelijk aan Markdown-brontekst. Er is geen waargenomen tekstuele herschrijving achteraf.
- **Actieve handelingen: geen door QA uitgevoerde bevestiging of bestelling en geen uitvoerende Main-operatie in deze twaalf serverselecties waargenomen.** Dit is geen zelfstandig databasebreed nul-schrijfbewijs.

## Minimale herstelgrens

Behoud de volledige owner-inventaris en onderscheid bij vergelijking een gekozen plan van de totale voorraad. Houd de getypeerde namen van bot, setup en strategie apart in het antwoord en de gespreksverwijzing. Laat een ongeverifieerde schermhint niet de actuele READ-bron van een expliciete AAPL-vraag naar BTC/EUR ombuigen. De vier fouten zijn waargenomen aan de bronkeuze en het oorspronkelijke Main-antwoord; geen postantwoordcontrole of antwoordherschrijving is nodig om hun meetlocatie te benoemen. Deze conclusies bewijzen geen verborgen modelredenering of universele oorzaak.
