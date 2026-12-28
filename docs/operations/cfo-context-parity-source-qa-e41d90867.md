# Onafhankelijke bron-QA — e41d9086737bc8196ac51a3d379b6ee277b7e667

**Verdict: SOURCE_BLOCKED (P2 eindantwoord).** Read-only bronreview met publieke synthetische in-memory proeven en bestaande tests. Geen provider, HTTP, DB, productie of beschermde QA; geen live-acceptatieclaim.

## Identiteit en scope

De worktree was schoon op de opgegeven SHA, opvolger van bevroren d283fea7146f48db50c9b232ff6dedb697e6e75c. De delta wijzigt de bot-ID-selectie, accountkas-feitenweergave en readordening. De originele 100-case-matrix, graderunner en 19 acceptatieasserties zijn ongewijzigd; frontend/mobile zijn behouden.

## Hersteld in bron: expliciete bot-ID voor gemengde geschiedenislezing

De `read_review_history`-subread bindt bij één of twee positief genoemde bot-ID's de actor opnieuw uit de actuele gebruikersvraag, ook wanneer dezelfde vraag cash of een andere accountbron vraagt. Model- of paginahints voor een ander asset en een oudere feedkaart mogen de gevraagde eigen actor niet vervangen. De adapter filtert de owner-repositorygeschiedenis op die actor, en de accountportefeuille blijft een afzonderlijke brede read (`selector={}`). Bij een afzonderlijke weekreflectie of rapport blijft diens bronidentiteit intact. Tests dekken direct uitgesloten bot versus ontkende koopactie, twee positieve bots, onbekende bot, ongebonden paar, Paper/Live en afwezige of tegenstrijdige kasbron. Ik vond in deze subread-correctie geen nieuwe owner-/pairlek of uitvoeractie.

## P2-blokker: complete bot+cashvraag eindigt in onterechte planverduidelijking

Exacte publieke synthetische vraag:

`Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen.`

Met een eigen SOL/EUR-besluit van bot11130 en een complete eigen Paper-portefeuille met €740 kas heb ik de echte `FinnResponsesReadExecutor(bound)` en vervolgens de echte `_minimal_read_answer` uitgevoerd. Beide gevraagde scopes waren `completed`: `read_review_history` en `read_portfolio`. De eindtekst noemt het juiste botbesluit en `€740,00 kas`, maar het terminale resultaat is **`clarification_required`**, reason **`source_moment_conflicts_with_source`**. De tekst voegt ongevragde fill-, positie- en kostprijsdetails toe en eindigt met: `Wil je eerst laten controleren welk opgeslagen plan bij deze positie of bot hoort?` De gebruiker vroeg geen planrelatie. De verduidelijkingsvraag is functioneel ongerechtvaardigd en kan de nuttige antwoordbeurt als onvoltooid markeren.

De nieuwe regressietest `test_mixed_cash_question_binds_owner_bot_before_page_asset_without_completing_cash` bewijst alleen tekstfragmenten (`bot 11130`, `€740,00 kas`) en het ontbreken van `Welke opgeslagen bot`. Hij controleert niet `status=completed`, het ontbreken van de planvraag of het onderdrukken van incidentele fills. Dit is een echte producer→ReadExecutor→finalizer-reproductie, niet slechts een modelantwoord of oude providerwaarneming. De statusfout blijft ook bestaan wanneer beide gevraagde bronscopes aanwezig zijn.

## Overige beoordeelde grenzen en checks

- Een ontbrekende kasbron geeft in de bestaande test geen voltooid gemengd antwoord. Tegenstrijdige kasbedragen worden niet als één zeker bedrag gepresenteerd; Live-kas vraagt niet de Paper-kas. Deze negatieve grenzen moeten behouden blijven.
- Directe botuitsluiting (`niet bot`) blijft één positieve actor, terwijl `niet kopen met bot` de genoemde bot behoudt. Twee positieve bots blijven afzonderlijk.
- De eerdere stock/ETF-partiële identiteit, unieke gehouden Paper-parent, scorevervolg en multi-bot-cases bleven in de relevante suite groen.
- Relevante zes testbestanden: **86 geslaagd**. Eigen exacte publieke producer→ReadExecutor→finalizer-proef: **terminale P2 bevestigd**.

Vervolg: herstel de eindantwoordroute voor de complete, expliciet genoemde bot+cashvraag zonder de ontbrekende/tegenstrijdige-kasgrenzen te versoepelen. Voer een nieuwe schone onafhankelijke bronreview uit vóór volledige releasegates. Dit oordeel is geen provider- of liveverdict.
