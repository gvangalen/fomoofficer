# Gerichte hertest queued PDF na productreparatie

De eerdere fout en haar bewijs blijven ongewijzigd in `/tmp/mobileqa-real-backend-addendum.md` (SHA256 `42c5b8e444923cbc7a78f71c40d3e7f44a98680668f11eddb7c3c9c402deaeba`). Ook het oorspronkelijke matrixrapport blijft ongewijzigd (SHA256 `d086c6895c36c18effe281ecb81cff7c264742939d111d2e08f3b4e3cc6d5512`).

## Identiteit

- Productbron `3f195d23c`, geïsoleerde lokale FastAPI `http://127.0.0.1:18001` met Redis DB 4/5 en queueprefix `mobile-parity-final-`.
- Nieuwe disposable gebruiker id 4 in uitsluitend `finn_local`. Inlogbestand `/tmp/mobileqa-final-owner-credentials.json` (0600), tokenbestand `/tmp/mobileqa-final-owner-token.json` (0600); waarden niet opgenomen.
- Oudere falende snapshots id 1 en 3 en hun oude Redis DB 0-queue zijn niet gewist of gewijzigd voor deze hertest.

## Positieve normale route

1. Nieuwe gebruiker logde via echte lokale auth in (200). Mobiele knop `Nieuw rapport genereren` riep `/api/report/daily/generate` aan (200); generation-status/history/latest retourneerden 200 en de mobiele rapportpagina toonde het rapport. Screenshot `/tmp/mobileqa-final-owner-390-report-generated.png`.
2. De bewaarde dagrapportidentiteit is `daily_reports.id=5`, owner 4. Het nieuwe snapshot heeft `id=5`, `user_id=4`, `report_id=5`, `status=ready`, `pdf_generated=true`, `file_size=142953`, `pdf_url=/reports/report_5.pdf`. Dit is geen hergebruik van de oude `report_id=0`-fout.
3. Het background-workerbestand `/tmp/fomo-mobile-real-pdfs/report_5.pdf` bestaat, is 142953 bytes, begint met `%PDF-`, SHA256 `af833eb20eb6d2ec5cdbcaa9316e11147f0af94cb26668114442ddd3cc1771a9`.
4. Het complete publieke snapshot retourneert 200 via zijn eigen token. De eigenaar-geauthenticeerde directe export voor dezelfde rapportdatum retourneert 200 `application/pdf`, 150298 bytes, `%PDF-`, SHA256 `b4ede4c3ca5486cdd662883664e74ff5baa4ee8abdbf7122b8cbdb4fcb7d1485`. De twee renderpaden produceren afzonderlijke bestanden.

## Negatieve toegangscontroles

Op deze nieuwe bron opnieuw gemeten met een tijdelijke lokale verlopen marker die daarna exact is verwijderd: onbekend token 404, verlopen token 410, incomplete oude snapshot 425. De complete nieuwe snapshot geeft 200.

## Oordeel

**De eerdere background-PDF-fout is voor de normale lokale nieuwe-owner-generatie opgelost.** De gerichte hertest is PASS op bron `3f195d23c`. Het oorspronkelijke bredere matrixoordeel blijft beperkt tot de daadwerkelijk uitgevoerde Paper/owner/CFO/browserpaden; imports, Live-bronwaarden en native apparaten zijn hierdoor niet alsnog bewezen.
