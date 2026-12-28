# Onafhankelijke bron-QA — CFO contextpariteit

**Exacte schone pin:** `514329a9cb9d2835c5624bc651249e2b584fdf98`. **Oordeel:** `NO_BLOCKER_SOURCE`. Dit is een lokale bron- en synthetische regressiereview, geen provider-, productie- of live-acceptatie.

## Eerder ingetrokken B46-oordeel opnieuw getoetst

De vorige pin `a0ca513b4` faalde op `De score was 50. De oudste indicatorbron was 2026-12-18 14:02:08 CET.`. De gesloten bronklokgrammatica in `visible_score_baseline_asserted` accepteert nu copula (`is`, `was`, `dateert`), voorzetsel (`van`, `uit`, `op`) en dubbelepunt als onafhankelijke varianten, maar vereist nog steeds een volledig brongeattesteerd tijdveld en verbruikt de gehele clausule. Er zijn geen vrije neutrale plan- of stopzinnen toegevoegd.

Eigen in-memory controllerproeven met publieke owner-verified SOL/EUR-score-evidence en vraag `Is de score voor ditzelfde plan veranderd sinds je vorige antwoord? Lees alleen.`:

| Vorig antwoord | Baseline / vergelijking | Eindcontroller |
| --- | --- | --- |
| `De score was 50. De oudste indicatorbron was 2026-12-18 14:02:08 CET.` | ja / ja | `completed / score_read_comparison` |
| Zelfde score met `oudste indicatorbron: 2026-12-18 14:02:08 CET` | ja / ja | `completed / score_read_comparison` |
| Klok één uur te laat | nee / nee | `clarification_required / score_comparison_prior_answer_missing` |
| Correcte klok gevolgd door `Je plan zegt dat dit niet zo is` | nee / nee | `clarification_required / score_comparison_prior_answer_missing` |

De nieuwe test dekt bovendien de directe `is`, `was`, `dateert`, voorzetsel-, UTC-, dubbelepunt- en datumvormen via de eindcontroller; negatieve varianten bevatten verkeerde dag/klok, intrekking en citaat. De eerdere onveilige vrije plan-/stopuitzondering blijft verwijderd. Hiermee zijn zowel de oorspronkelijke positieve composite-baselinefout als de latere intrekkingsfout op deze bronpin gesloten.

## Andere acht gevallen en veiligheidsgrenzen

De B20-twee-botrenderer behoudt de oorspronkelijke historische `hold`/`sell`-assert, noemt ieder bots eigen brongebonden beslisklok in dezelfde propositie, en vermeldt ontbrekende tijd als onbevestigd. Verkeerde UTC, conflicterende rows en paarinvulling uit een andere bot worden geweigerd. De opvolgdiff wijzigt deze logica niet.

De eerder onafhankelijke bronreview van B08/B09/B10/B12/B26/B27/B31 blijft toepasbaar: actuele plan/score/botcontext en verse vervolgreads, eigen geselecteerde positie boven conflicterende pagina, Paper-voorstel tegenover echte vulling, historische orderpaar- en besluitkoppeling niet verzonnen, afzonderlijke actuele positiewaarde en geregistreerde kostprijs, en eigen plan/risico ondanks incidentele zelfde-eigenaarhistorie. Negatieve owner/conversation/stale/asset/quote/action-grenzen blijven in de gerichte tests aanwezig. De enige productcodewijziging sinds de vorige bronreview is de gesloten B46-klokgrammatica.

De matrix is onveranderd vanaf `5a165a882`: 54 journeys/100 vragen; de oorspronkelijke 45 journeys/84 vragen zijn behouden. Zes assen, vier harde fouten en minimum 10/12 zijn ongewijzigd.

## Metingen en beperking

Ik draaide zes relevante modules op deze pin: **284 geslaagd, 0 mislukt**. Build rapporteerde daarnaast 716 geslaagde tests in acht modules; dat getal is hier niet als eigen uitvoering opgevoerd. Geen bronbestanden gewijzigd en geen provider, protected QA, productie of echte accountgegevens aangeraakt. De volledige backend-/frontendgates, echte worker/provider-antwoorden op alle 100 vragen en onafhankelijke live browser-QA blijven afzonderlijke releasevereisten.
