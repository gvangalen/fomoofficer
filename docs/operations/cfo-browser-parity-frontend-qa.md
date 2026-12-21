# Onafhankelijke frontend bron-QA — browsercontext

Scope: read-only review van dirty frontend delta op HEAD 17e in `/Users/gvangalen/.codex/worktrees/cfo-browser-context-parity-repair-20261221/fomoofficer`: `lib/finnAssetIsolation.js`, nieuwe `tests/finn-browser-context-parity.test.mjs`, en `package.json` registratie. De parallelle backendwijziging is niet beoordeeld. Geen bron- of testbestanden gewijzigd.

## Oordeel

**NO_BLOCKER_FRONTEND_SOURCE binnen deze scope.** De requestbuilder laat een eenduidig positief expliciet paar of bekende hoofdletterticker de oude flow-/paginakeuze vervangen. Bij instrumentconflict wist hij bot-, setup-, strategie-, markt-, feed-, naam- en flowhints. Een vergelijking met twee positieve paren levert `symbol=null`, `quote_currency=null` en geen entiteit-ID op. Een vraag zonder instrument behoudt de bestaande contextlogica; dit blijft een clienthint en geen bewijs van eigenaar of bot.

## Bewijs

- Gericht `node --test` op nieuwe paritytest, beide accountswitch-tests en nabije watchlist/chat/command/workspace-tests: **82/82 pass**, exit 0.
- Canoniek `npm run test:commands -- --test-reporter=dot`: **162/162 pass**, exit 0. De nieuwe test is in dit script opgenomen.
- Eigen read-only directe probes met `/bot` BTC/EUR en oude bot/setup/strategie/markt: `Niet BTC/EUR maar BTC/USDT` → BTC/USDT zonder IDs; `Vergelijk BTC/EUR en BTC/USDT` → geen geselecteerd paar of IDs; `SOL/EUR, niet BTC/EUR` en `Niet SOL/USDT, maar SOL/EUR` → SOL/EUR zonder oude IDs; kale `SOL` → SOL zonder quote/IDs; lowercase expliciet `btc/usdt` → BTC/USDT zonder oude IDs; vraag zonder instrument behoudt BTC/EUR en geselecteerde bot. Een gemengde SOL plus BTC/EUR vraag selecteert geen van beide.

## Grenzen

Deze controle bewijst de lokale requestbuilder en Node-tests. Zij bewijst geen browserweergave, serverselectie, eigenaarbinding, opgeslagen antwoord of live QA. De parser herkent opzettelijk alleen expliciete paren of tickers uit de aangeleverde context; natuurlijke assetnamen gaan naar de backend. Een kale ticker op dezelfde zichtbare assetpagina mag nog de zichtbare quote meenemen, als paginahint; servervalidatie blijft vereist.

## Hertest na stale-flowcorrectie

De extra wijziging bepaalt de vraaghint vóór het samenvoegen van `latestAssistantState`. Bij een expliciet MSFT-subject wordt een oudere BTC-flow met setup-, strategie- en markt-ID niet langer in de request gekopieerd, ook als `commandContext.symbol=MSFT` de uiteindelijke symboolvergelijking anders zou laten slagen. Directe probe bevestigt `MSFT/USD` zonder oude IDs of naam. Een nieuwe `SOL/EUR` vraag en een twee-paarvergelijking blijven eveneens zonder oude IDs. Gerichte suites nu **83/83 pass**, `npm run test:commands` **163/163 pass**. De eerdere frontendbronclear blijft geldig.

Afgebakende bestaande rand: in een synthetische *vraag zonder instrument* met `commandContext.symbol=MSFT` en een oudere BTC-flow blijven BTC setup-/strategie-/markt-ID aanwezig terwijl het uiteindelijke symbool MSFT is. Deze delta is expliciet beperkt tot instrumentvragen en laat assetless gedrag onveranderd; daarom geen regressieblocker voor deze drie frontendbestanden. Dit scenario vergt een aparte end-to-end bron-/requestcontrole als de commandcontext in de werkelijke UI bij assetless vervolgvragen kan blijven staan. Geen eigenaarbewijs mag uit die client-IDs volgen.

## Tweede hertest: vrije vervolgvraag na oud commando

De eerder vermelde commandoseam is nu in de frontend afgedekt. `AIAssistant` laat de oude `commandRequest` in de host staan; `handleChat` kopieert diens context. De requestbuilder laat die oude commandosubjectvelden nu weg wanneer een voltooide chatflow bestaat, de nieuwe vrije vraag verschilt van de originele commandovraag, en er geen actieve `feed_item_id` is. De eerdere flow blijft het assetloze gespreksanker.

Read-only directe probe: oud commando BTC/EUR met setup/strategie 502/503, huidige flow MSFT/USD en assetloze vervolgvraag → `MSFT`, geen oude IDs; de exact originele BTC/EUR-commandovraag behoudt BTC/EUR en zijn IDs; actieve feed-ID blijft apart behandeld. Gerichte frontendtests **84/84 pass**; geregistreerde `npm run test:commands` **164/164 pass**, beide exit 0. De eerdere assetless-rand in de vorige paragraaf is hiermee voor deze gemeten hostflow opgelost. **NO_BLOCKER_FRONTEND_SOURCE** blijft het oordeel, zonder backend- of liveclaim.
