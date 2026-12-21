# Security en structurele bronreview — 3fb54e3e0185a349b8ed9407b9310ec761d1f406

**Oordeel: scoped source CLEAR.** Read-only review van de schone delta tegen 4ddb237fe326c22e880eb869a72372739662657d en de vier bestaande reparatiefamilies. Dit is geen provider-, runtime-, release- of live-acceptatie. De eerdere 4ddb NOT CLEARED blijft een correcte historische meting.

## Eerder P2 gesloten

De 4ddb-fout was een verkeerde bronprojectie binnen dezelfde eigenaar, **geen cross-owner lek**: een expliciet uitgesloten SOL/USDT-paar of SOL-asset kreeg toch de gehouden Paper-bot 12438 als onderwerp en toonde diens kas/waarde/kost. De nieuwe `excluded_catalog_symbol_mentions` verwijdert eerst direct uitgesloten slash-paren, zodat `niet Solana/EUR` de positief gevraagde SOL/USDT-bot niet wist. `unique_held_paper_read_subject` weigert daarna alleen wanneer de geselecteerde botasset direct uitgesloten is of zijn exacte genormaliseerde paar in `excluded_trading_pair_mentions` staat. `known_read_facts` en de partial source-question route verwijderen uitgesloten assets eveneens uit de te projecteren assetfeiten. Dit verandert geen algemene positieve selector of bronrecht.

Eigen volledige publieke `_minimal_read_answer`-proeven met de SOL-turn-2 fixture:

| Toegevoegde tekst | Resultaat |
| --- | --- |
| `Niet SOL/USDT.`, `Niet Solana/USDT.` | Clarification zonder bot 12438-kas, positiewaarde of SOL/USDT-setup |
| `Niet SOL.`, `Niet Solana.`, `Not Solana.`, `Ohne Solana.` | Clarification zonder genoemde SOL-botfeiten |
| `SOL/USDT, niet Solana/EUR.` | Behoudt bot 12438-kas en positiewaarde voor positief SOL/USDT |
| `SOL/USDT, niet Solana/USDT.` | Weigert de botprojectie |

Een onafhankelijke accountkas mag als eigenaarbreed feit blijven bestaan; die is niet de uitgesloten botkas. De parser bewijst alleen direct begrensde uitsluitingen, geen algemene taalinterpretatie.

## Geërfde grenschecks

- De servergemarkeerde actor is geen zelfstandig plan- of scorebewijs: de directe eigenaargebonden setup/strategie/botbron, parent- en instrumentrelatie, score, bronmoment, bedrag/valuta en turn-contract worden opnieuw gecontroleerd. De ruwe trace blijft voor conflictcontrole. Identieke herhaalde reads vormen één actor; afwijkende actor/status/score of bronklok niet.
- Een nauwe `unverified_workspace_bot`-view met lege bots is onbekendheid. Een aanwezige same-bot rij wordt materieel vergeleken, inclusief kas/hoeveelheid/waarde/kost/waarderingsvelden; een complete view zonder actor blokkeert.
- Een uniek gehouden subject vereist een volledige, coherente Paper-account en complete parentinventaris met één positieve finite positie. Andere of onbekende bot, Live, onduidelijk parent/paar en expliciet nieuw asset/paar geven geen botprojectie. Een ongebonden Paper-fill blijft los van het geplande besluit.
- De accountscore uit `read_setup_market_matches` wordt alleen aan dezelfde setup-ID, symbol/pair/quote/market, band/status en oudste bronmoment gekoppeld. Zij bewijst geen botbesluit of aankoop. Kalender-DCA 0–100 blijft een niet-onderscheidende scoreband; de gelezen koopdag en eerder gepland besluit zijn afzonderlijk.
- Geen wijziging aan authenticatie, actieautorisatie, voorstelbevestiging, brokeruitvoering of opslag in deze delta.

## Eigen validatie en limieten

Exacte commit en schone werkboom gecontroleerd. `pytest -q --disable-warnings` op `test_cfo_provider100_multicall_projection.py` en `test_asset_catalog_canonical_symbols.py`: **25 passed**. De tabel hierboven is een extra in-memory volledige-controller-proef; geen repositorybestanden gewijzigd. De door Build gemelde 20 publieke/2461 CFO/1324 runtime tests zijn niet door mij uitgevoerd. Full backend, worker, provider100 en onafhankelijke inhouds-QA blijven afzonderlijke gates.
