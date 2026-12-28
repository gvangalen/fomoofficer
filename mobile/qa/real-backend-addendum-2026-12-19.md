# Aanvullende lokale QA na het oorspronkelijke rapport

Het oorspronkelijke rapport `/tmp/mobileqa-real-backend-report.md` en zijn SHA256 `d086c6895c36c18effe281ecb81cff7c264742939d111d2e08f3b4e3cc6d5512` blijven ongewijzigd.

## Echte koershistorie en backtest

- Uit de openbare Binance `BTCEUR`-klines zijn 34 gesloten dagelijkse OHLC-candles van 2026-11-15 t/m 2026-12-18 in uitsluitend de geïsoleerde lokale `market_data_7d` opgenomen. Bronmoment en metadata staan in `/tmp/mobileqa-real-klines-evidence.json`. De legacy tabel bevat alleen `symbol='BTC'` en geen `market_id`/quote; deze opslag bewijst dus geen eigen exacte pairidentiteit.
- `/api/market_data/7d?symbol=BTC` retourneert 200 en 34 rijen. De exacte eigenaar-geauthenticeerde `/api/assets/chart-candles?tradingview_symbol=BINANCE:BTCEUR&interval=D` retourneert 200 en 220 echte provider-candles.
- Backtest voor de disposable Paper-bot geeft voor `default`, `conservative` en `aggressive` telkens HTTP 200, `ok=true`. Elk resultaat heeft 0 trades omdat er geen historische scores zijn. De mobiele standaardkaart toont de uitkomst en `Te weinig data voor een betrouwbare analyse` in `/tmp/mobileqa-final-390-backtest.png`. Backtest-berekening met werkelijk trades blijft ongetest.

## Responseverlies en herstel

- Met Playwright is exact één kleine virtuele Paper-verkoop gestart. De browserrespons van `POST /api/orders/manual` werd afgebroken; de server had de order wel verwerkt. De UI blokkeerde een nieuwe order, ook na reload. `Orderstatus opnieuw controleren` riep de owner-scoped statusroute aan, kreeg `filled` en ruimde de pending UI op.
- Het aantal trades ging van 2 naar 3, dus één commit; geen tweede plaatsing door de herstelactie. Screenshot `/tmp/mobileqa-real-390-response-loss-recovered.png`. De opzettelijk verloren POST-respons heeft geen browser-HTTP-status; serverstatus en ledger bewijzen de commit.

## Background-PDF: nieuw defect

- De directe authenticated dagrapport-export bleef 200 `application/pdf`, 208388 bytes met `%PDF-` magic.
- Een nieuw dagrapport van de tweede disposable gebruiker maakte snapshot id 3. De aparte background-PDF-worker zette dat snapshot op `generating` en opende de lokale printpagina. Die pagina kreeg van `/api/public/report` HTTP 425 `Report not ready`; `#print-ready` ontbrak. Na 90 seconden werd het snapshot `failed`, zonder PDF in de lokale uitvoermap.
- Oorzaak in code: `celery_task_generate_pdf.py` zet status `generating` vóór print; `report_service.py:get_public_report` accepteert alleen `status == ready`; de worker zet `ready` pas ná succesvolle PDF. De markerselector-fix alleen verhelpt deze statuscirkel niet.
- Bewijs: `.local-mobile-parity/report-worker.log` omstreeks 21:15–21:16, `/tmp/mobileqa-local-print-failure.png`. Het oorspronkelijke testaccount-snapshot id 1 had eerder al een fout; id 3 is een nieuwe normale generatie na de selector-fix. Geen productie- of gewone accountgegevens zijn gewijzigd.

## Aangepast scope-oordeel

**Lokale Paper-, owner-, chat-, chart-, drie backtestscenario's en directe dagrapport-PDF blijven geslaagd. Background-PDF is NIET GESLAAGD door een concreet productdefect.** Exchange-import, Live-waarden, backtest met historische scores en native apparaten blijven ongetest.
