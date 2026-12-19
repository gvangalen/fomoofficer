# Mobiele parity-QA: geïsoleerde lokale backend

## Scope

Runtimebron `df088d78a`; opvolgende `5d54615aa` verandert alleen dubbele `+ Nieuwe bot`-tekst; `dbb8ab72c` wijzigt alleen een frontendtest. Mobiele webexport op poort 8088 gebruikt de echte lokale FastAPI op 18001. Twee disposable gebruikers en één disposable admin bestaan uitsluitend in `finn_local` op Postgres 55434 en Redis 56381. Geen fetch-mocks, productie, Live orders, exchange-sleutels of brokeracties. Tijdelijke inlogbestanden: `/tmp/mobileqa-local-credentials.json` en `/tmp/mobileqa-local-admin-credentials.json` (0600; waarden niet opgenomen). BTC/EUR-prijs kwam uit openbare Binance-ticker met werkelijk bronmoment; account/plans/bots zijn testdata.

## PASS — daadwerkelijk gemeten

| Onderdeel | Resultaat |
| --- | --- |
| Auth en owner | Twee echte logins 200, `/api/auth/me` per owner correct. Cross-owner bot/preview 404; adminroute voor normale gebruiker 403. |
| Paper portfolio | Twee bots zichtbaar. €5 virtuele cashtransfer en idempotente replay, zonder dubbele balansmutatie. Eindcash €44,40 en BTC-waarde €5,57. |
| Paper order | Wekelijkse DCA buiten maandag `PAPER_DCA_NOT_DUE`; na wijziging van uitsluitend disposable setup naar dagelijks: preview, koop €10 en kleine verkoop `filled`. Dezelfde koop-key geeft `duplicate=true`, dezelfde order en geen tweede balansmutatie. Tweede nieuwe koop in dezelfde periode blokkeert `PAPER_DCA_PERIOD_ALREADY_USED`. |
| Orderstatus | Owner + juiste bot/key geeft `filled`; andere owner of bot geeft `unresolved`. |
| Reassess | Mobiele expliciete bevestiging, `/api/bot/paper/reassess` 200, `Serverstatus: Verwerkt`; geen extra trade. |
| Analyse | Exacte BTC/EUR-watchlist en werkruimte uit echte owner-API, 200. |
| CFO | Echte chat/run geeft cash €44,40 en BTC-positie €5,57, gelijk aan portfolio. |
| Schermen | Portfolio, Analyse, Plan, Bots, CFO, Report, Strategies en Profile renderen op 390 en 320 px met lokale API. |
| Admin | Disposable lokale admin: vier tabs AI, Telemetrie, Gebruikers en Systeemlogs renderen op 390/320 px, GETs 200. Normale gebruiker 403. Geen adminmutaties. |
| Rapport/PDF | Mobiele knop `/api/report/daily/generate` 200; status en latest 200; rapport gerenderd, history bevat `2026-12-19`. Geauthenticeerde PDF GET 200 `application/pdf`, 208388 bytes, `%PDF-` magic. Dit lukte na lokale testschemareparatie. |
| Brokerstatus | Instellingen en Bitvavo/Bybit-keuze openen; status/balansroute retourneert lege lokale koppelingen. Geen sleutelwijziging. |

## Beperkt of ongetest

| Onderdeel | Waarneming | Status |
| --- | --- | --- |
| Backtest | Echte POST `/api/backtest/bot/1` geeft 400 wegens ontbrekende historische koersen; UI toont expliciete melding. | Foutpad PASS; positieve berekening UNTESTED. |
| Exchange-import | Zonder gekoppelde bron/sleutels geven owner GETs `/api/bot/exchange-trade-imports` en `/api/bot/bybit-derivatives` 404. | Positieve sync, fills en importreview UNTESTED. |
| Live portfolio | Read-only route 200, zonder lokale brokerkeys geen waardes of Live bots. | Lege toestand PASS; echte Live-waardes en Live orders UNTESTED. |
| Historische grafiek | Eén echte openbare BTC/EUR-ticker, geen 7-daagse candles. | Historische reeks UNTESTED. |
| Netwerkonderbreking tijdens order | Statusroute, durable idempotency en replay bewezen. | Exacte mobiele offline/crash-herstarttransitie UNTESTED. |
| Native apparaten | Mobiele webexport getest. | iOS/Android-runtime en fysieke toestellen UNTESTED in deze matrix. |

## Bewijs

- `/tmp/mobileqa-final-390-portfolio-paper.png`
- `/tmp/mobileqa-final-390-watchlist.png`
- `/tmp/mobileqa-real-390-paper-sell-confirmed.png`
- `/tmp/mobileqa-real-390-cfo-response.png`
- `/tmp/mobileqa-final-390-report-generated.png`
- `/tmp/mobileqa-final-390-backtest.png`
- `/tmp/mobileqa-final-390-broker-selector.png`
- `/tmp/mobileqa-final-{390,320}-{portfolio,watchlist,setup,automation,cfo,reports,strategies,profile}.png`
- `/tmp/mobileqa-final-{390,320}-admin-{ai,telemetry,users,logs}.png`

## Scoped oordeel

**PASS voor de geteste echte lokale Paper-, owner-, rapport/PDF- en mobiele browserflows. Geen volledige desktopparity-acceptatie.** Positieve imports, backtest, Live-data en native apparaatwerking vergen eigen fixtures of omgeving en zijn hier niet bewezen.
