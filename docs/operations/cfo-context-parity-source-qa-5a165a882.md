# Onafhankelijke bron-QA — CFO contextpariteit

**Pin:** `5a165a88203909d71fa36c0ac61b1aae8725803f` (schone HEAD bij review). **Oordeel:** `SOURCE_BLOCKED`. Dit is een lokale bron- en testreview, geen provider-, deployment- of live-acceptatie.

## Blokkades

### P1 — Twee-botvergelijking mist beide beslisklokken (B20)

`backend/services/finn_v2_source_moment_partial.py`, `_multi_bot_decision_partial` (regel 84 e.v.), bouwt per bot een regel uit actie, Paper/Live en gebonden of ongebonden paar. De functie leest of projecteert `decision_ts`/`decision_date` niet. De B20-doelstelling verlangt het eigen laatste besluit **en de tijd** per expliciet genoemde bot. Een in-memory bronproef met bot 129 `hold` op `2026-12-20T13:00:00+00:00` en bot 304 `buy` op `2026-11-27T09:08:55+00:00` levert beide acties en het correcte paarverschil, maar geen van beide tijdstippen. De nieuwe B20-tests rond regel 180 en 206 bevatten of controleren geen beslisklokken. Daarom kan een antwoord deze route zonder de gevraagde bron/tijdwaarde voltooien.

Correctie moet de tijd per bot alleen uit dezelfde eenduidige eigen decisionrow halen, met expliciete beperking bij ontbrekende of tegenstrijdige klok. Test ook twee gebonden bots en een ongebonden bot, zonder een tijd van de andere bot over te nemen.

### P2 — Zichtbare scorebaseline wordt bij normaal antwoord weggegooid (B46 en vervolgvragen)

`backend/services/finn_v2_source_moment_claims.py`, `visible_score_baseline_asserted` (regel 2070 e.v.), gebruikt `re.fullmatch` op het **hele** vorige antwoord. Alleen een kale positieve scoreszin wordt geaccepteerd. Een correct zichtbaar antwoord met score plus vereiste bronklok wordt afgewezen. Reproductie zonder database/provider:

| Vorig antwoord | Baseline herkend |
| --- | --- |
| `De score voor SOL/EUR was 50.` | ja |
| `De score voor SOL/EUR was 50. De oudste indicatorbron was van gisteren.` | nee |
| `Laatst gelezen score voor SOL/EUR: 50/100; oudste indicatorbron 18 december 2026.` | nee |

`verified_score_read_comparison` kan dan niet vergelijken en de nieuwe fallback meldt ten onrechte dat in het vorige antwoord geen verifieerbare score stond, hoewel die expliciet zichtbaar was. De test rond regel 348 dekt wel afwezige, ontkende, gecorrigeerde en verkeerde-paarwaarden, maar niet een positieve score in een normaal meerzinnig CFO-antwoord. Correctie moet positieve brongebonden score in lopende tekst herkennen en tegelijk citaten, vragen, ontkenningen, retracties en ander paar uitsluiten.

## Overige beoordeelde grenzen

- De oorspronkelijke 45 journeys/84 vragen zijn byte-equivalent behouden als eerste deel van de matrix; negen gedeelde-eigenaarjourneys met 16 vragen zijn toegevoegd tot 54/100. Minimum 10/12, zes beoordelingsassen en vier harde fouten bleven gelijk.
- Lokale fixturecoherentie was 9/9 volgens het afzonderlijke PostgreSQL-diagnoserapport; de nieuwe BTC/USDT-paginahint wijst naar een werkelijk gezaaide eigen gerelateerde bot, en de primaire risicofixture heeft een opgeslagen buy/planned €10 zonder opgeslagen stop. Dit bewijst uitsluitend fixturebouw.
- De nieuwe bronproeven controleren dat ongerelateerde en eigen incidentele fills geen actuele planfeiten verdringen, dat Paper-besluit geen vulling wordt, dat bekende geregistreerde kostprijs bij onbekende waardering blijft staan, dat een eigen huidige positie bij het unieke plan hoort en dat een expliciete asset of bot de paginahint niet stilzwijgend erft.
- Verduidelijkingsbeurten dragen alleen een owner- en source-verified setupidentiteit door; de follow-up leest plan, score en botstatus opnieuw. Tests dekken andere eigenaar, andere conversatie, niet-directe beurt en ontbrekende expliciete identiteit.
- B08/B09/B10/B12/B26/B27/B31 hebben gerichte synthetische regressies, maar providerkwaliteit voor alle natuurlijke formuleringen is niet door deze bronreview vastgesteld. Voor B46 is de veilige afwijzing van een onbewezen scorevergelijking getest, maar de positieve samengestelde baseline ontbreekt zoals hierboven.

## Uitvoering en beperkingen

De twee nieuwe testbestanden zijn op deze pin opnieuw uitgevoerd: **23 geslaagd**. De in-memory positieve-baseline- en twee-botklokproeven reproduceren bovenstaande gaten. Door Build gerapporteerde bredere groene suites zijn geen substituut voor de twee rode inhoudelijke bewijzen. Ik heb geen bronbestanden gewijzigd en geen provider, protected QA, productie of echte accountgegevens aangeraakt. De laatste 46-case browser-QA en bestaande-run transport/storage blijven buiten dit oordeel.
