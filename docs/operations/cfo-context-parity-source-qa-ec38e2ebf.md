# Onafhankelijke exacte bron-QA — ec38e2ebf

**SOURCE_BLOCKED** voor schone pin `ec38e2ebfe6e4bc383badf8d86c651c9f32359c7` in `/Users/gvangalen/.codex/worktrees/cfo-provider100-price-source-cert/fomoofficer`, tegen bevroren `78a071a175ad644086b5386b7606c53c6c142e3c`. Read-only publieke in-memory review. Geen provider, HTTP, DB, protected fixture, productie of productbron gewijzigd. Dit is geen inhoudelijke provider- of liveacceptatie.

## P2 blocker: koers zonder expliciet prijszelfstandig naamwoord blijft ongecertificeerd

De nieuwe `_usd_price_fields_supported` in `backend/fomoofficer-backend/backend/services/finn_v2_responses_answer_verifier.py` controleert USD-bedragen alleen in een cel met een expliciet woord zoals `koers`, `notering`, `prijs`, `entry` of `stop`. De gebruiker vraagt precies naar de **AAPL/USD-koers**. De actuele `read_market_snapshot` bevat **$80** voor AAPL/USD; de aan AAPL gekoppelde strategie bevat een afzonderlijke **USD-basis $10**. De optionele `read_portfolio`-rijen zijn verwijderd om bronrollen scherp te toetsen.

Met de bestaande publieke `_trace()` en `_answer()` uit `test_cfo_usd_strategy_source_scope.py` worden de volgende foutieve modelantwoorden toch onveranderd **`completed`**:

- `AAPL/USD staat op $10.`
- `AAPL/USD noteert $10.`
- `AAPL/USD handelt op $10.`
- `AAPL/USD = $10.`

Ook `De waarde van AAPL/USD is $10.` passeert. Dezelfde onjuiste waarde mét expliciet label, `De AAPL/USD-koers is $10.`, wordt wel terecht `clarification_required/usd_price_field_unverified`. De correcte `$80`-koers passeert. De vraag en pair maken de korte zinnen ondubbelzinnig koersclaims; het USD-strategiebedrag is geen bewijs voor een koers. Er blijft dus een gebruikerszichtbare fout in dezelfde geldrolfamilie als op 78a. Een prijsclaim moet aan de getypeerde marktprijsbron worden gebonden, ongeacht of de zin het woord `koers` herhaalt.

## Herstelde 78a-grenzen en overige checks

De twee eerder gemeten P2's met expliciete prijslabels zijn hersteld: bewezen EUR-basis €25 plus bewezen AAPL/USD-koers US$346,61 blijven nu ook in één zin met komma of `en` `completed`; een onjuiste `De AAPL/USD-koers is $10.` met bronkoers $80 wordt geweigerd. Gelijke strategie- en koersgetallen worden alleen via de afzonderlijke prijsbron toegelaten. De da874/2118 BTC-basis met een EUR-bijzin/entry- of koerswoord blijft geweigerd. Bestaande canonieke USD-basis-actornegatieven, wrong pair/instrument, onbevestigde opgeslagen levelvaluta, bronmoment, prijsveld, gemengde EUR-basis/USD-prijs en tabel-/haakjesvormen zijn in de gerichte tests groen gebleven. De nieuwe koersbroncontrole zit na de bestaande result-finalizer en wijzigt afgeronde antwoorden naar `clarification_required` wanneer zij een expliciete USD-prijsclaim niet kan certificeren.

## Meting en grens

HEAD en schone status bevestigd. Diff 78a→ec38 gelezen, inclusief verifier, finalizer, bronprojectie en tests. Vier gerichte backendmodules `test_cfo_usd_strategy_source_scope.py`, `test_finn_plan_price_answer.py`, `test_cfo_context_parity_repair.py` en `test_cfo_provider100_five_repairs.py`: **121 passed**. De eigen bovenstaande tegenproef is rood op eindantwoordstatus. Geen nieuwe provider100, volledig backend-, worker-, transport- of livecontrole. Oorspronkelijke 54 journeys/100 beurten, rubric, runner, 19 asserts en clientbomen zijn niet gewijzigd.
