# Onafhankelijke bron-QA — be49cef9b252264adbc6825cdb0aea246075077f

**Verdict: NO_BLOCKER_SOURCE binnen deze bronreview.** Read-only lokale bronanalyse, publieke synthetische in-memory proeven en bestaande tests. Geen provider, HTTP, DB, productie of beschermde QA; geen runtime- of live-acceptatieclaim.

## Identiteit en scope

De worktree was schoon op de opgegeven SHA, opvolger van bevroren 5c17de92e815b898b467a1e729946ccbfe6762f7. De enige productcodewijziging betreft de helper die een Paper-bot als bronleestarget kiest. Het originele 100-case-matrix-JSON, de graderunner en de 19 acceptatieasserties verschillen niet van de vorige pin; client92c valt buiten deze backenddelta.

## Exact handelspaar als leestarget, niet als bewijs van bezit

`position_plan_read_target` kiest bij een door de gebruiker geschreven exact handelspaar één eigen Paper-bot met hetzelfde paar en een verifieerbare setup-/strategy-/bot-ID. Ontbrekende of nul hoeveelheid verhindert een read van dat plan niet; dit zegt op zichzelf niets over een open positie. Een negatieve of niet-eindige hoeveelheid, onbekend of ander paar, onvolledige meerbotdekking, dubbele bot-ID, twee bots met hetzelfde paar of een Live-rij verhindert die selectie. Zonder genoemd paar blijft de oude strengere regel gelden: één werkelijk aangehouden positie met positieve eindige hoeveelheid en volledige dekking.

Lokale pure proeven: met BTC/USDT-bot7 en onbekende hoeveelheid is het leestarget `{asset:BTC, setup_id:9, bot_id:7, environment:paper, quote_currency:USDT}`; zonder exact paar is er geen target. De feitelijke Paper-bot-tekst zegt bij onbekende hoeveelheid `BTC-positie niet verifieerbaar`, bij nul `geen open BTC-positie`, en pas bij positieve hoeveelheid dat een positie aanwezig is. Er wordt dus geen onbekend bezit tot bekend bezit verheven door de leestarget-helper.

## Werkelijke huidige expliciete-paarroute

De nieuwe helperbranch is momenteel **geen dispatchpad voor een expliciete-paarvraag**: zijn enige FrontDoor-aanroep volgt op `bot_position_coaching_asset`, dat een genoemd pair afwijst. De bestaande expliciete-paarcoachroute gebruikt `asks_pair_position_decision` en leest met het exacte userpaar. Ik heb die echte FrontDoor-route met een publieke synthetische BTC/USDT-vraag en ontbrekende `position_qty` uitgevoerd: zij dispatchte één owner-read met `{asset:BTC, quote_currency:USDT, environment:paper}`, zonder provider; de eindtekst zei `Ik kan je genoemde Paper-positie in deze uitlezing niet bevestigen` en claimde geen open positie. De bestaande pair-route-tests controleren ook score/plan/legacy-bot-scheiding en sibling-paargrenzen. Deze helperfix herstelt dus het oorspronkelijke directe helpercontract, maar een groene helpertest is op zichzelf geen bewijs dat iedere natuurlijke expliciete-paarformulering via die helper loopt. Ik vond geen concrete zichtbare fout in de bestaande expliciete-paarroute door deze delta.

## Overige grenzen en metingen

De eerdere bot+cash, same-event-conflict, unieke gehouden parent, partiële stock/ETF-identiteit, scorevervolg en multi-bot-cases bleven in de gerichte suite groen. Geen verandering aan auth, owner-repositorygrens, acties of historische orderpaarbewijs in deze delta.

- Zes relevante testbestanden, inclusief de onveranderde oorspronkelijke exacte-USDT-helpertest: **90 geslaagd**.
- Eigen publieke helper- en werkelijke FrontDoor-pairrouteproeven: onbekende hoeveelheid leidt tot bronread, maar niet tot een open-positieclaim.
- Geen full backend, provider100, CI of onafhankelijke beschermde live QA in deze review. `NO_BLOCKER_SOURCE` geldt voor de beoordeelde lokale broncode; die verdere gates moeten afzonderlijk slagen.
