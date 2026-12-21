# Onafhankelijke bron-QA — 3fb54e3e0185a349b8ed9407b9310ec761d1f406

**NO_BLOCKER_SOURCE binnen deze uitsluitingsreparatie en de aangrenzende lokale broncontracten.** Worktree `cfo-provider100-excluded-held-subject/fomoofficer` stond schoon op de genoemde SHA. Dit is geen herhaalde provider100-proef, runtime- of liveacceptatie. De eerdere `27421`-uitkomst **NOT_ACCEPTED_LOCAL100** blijft gelden totdat een nieuwe volledige providerproef op exact deze pin is afgerond.

## Meting

- Diff vanaf schone `4ddb237fe326c22e880eb869a72372739662657d`: catalogusuitsluitparser, Paper-subject/known-facts-consument, minimal-answer-assetfilter en drie nieuwe publieke regressies. Originele matrix100, rubric, runner, 19 asserties en clienttrees zijn niet gewijzigd.
- Eigen pytest op multi-call-consument, providercontract, twee-bot-verifier en historische-week-/bronmoment-/prijsregressies: **141 geslaagd**, exit 0. Bestaande Pydantic-waarschuwingen blijven aanwezig.
- Geen code of test gewijzigd; geen HTTP/DB/provider/worker/productie of beschermde QA-data aangeraakt.

## Herbeoordeling van de 4ddb-blokker

De geselecteerde gehouden SOL/USDT-Paper-bot wordt niet meer als intern subject gekozen wanneer de gebruiker direct `Niet SOL/USDT`, `Niet Solana/USDT`, `Niet SOL`, `Niet Solana`, `Not SOL` of `Zonder SOL` toevoegt. Dezelfde uitsluiting wordt ook in het latere bekende-feitenpad toegepast: een verduidelijking mag geen botkas €240, positiewaarde €8, kostprijs €10 of 0,1 SOL van de uitgesloten actor tonen. De nieuwe publieke consumerproeven controleren zowel de helper als de uiteindelijke antwoordtekst. Een expliciete positieve scope `SOL/USDT, niet SOL/EUR` behoudt juist de bewezen USDT-bot en botkas. Een Live-verzoek of expliciete andere botnaam leent geen Paper-heldfeit.

De parser houdt een negatief handelspaar apart van een negatief basisasset: `niet SOL/EUR` sluit niet alle SOL uit, terwijl `niet SOL` de huidige SOL-actor wel uitsluit. Aliassen worden via de bestaande catalogus en paarcanonicalisatie beoordeeld. De globale positieve selectors en actiegrenzen zijn in deze delta niet verruimd.

## Overige grenzen

De geërfde vier providerfoutfamilies blijven met de publieke synthetische consumerproeven groen: exacte account-matchscore met bronklok, coherente herhaalde eigenaarbotlezingen, uniek gehouden Paper-bot voor kas/waarde/kostprijs zonder verzonnen fill-koppeling, en kalender-DCA 0–100 zonder valse scorepoort. Ook de oorspronkelijke historische tijd-, scorebronmoment- en USD-prijsregressies bleven in de eigen gerichte set groen. Deze metingen bewijzen geen nieuwe modelkwaliteit of bronbeschikbaarheid in een echte provider100-run.

Geen concrete bronblokker aangetroffen binnen deze scope. Volledige backendgate en daarna onafhankelijke provider100-content-QA blijven afzonderlijke stappen.
