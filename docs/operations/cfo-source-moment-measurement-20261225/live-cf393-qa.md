# Onafhankelijke gewone UI3-QA — cf393

**Eindverdict: NOT_ACCEPTED voor deze drie gewone live leesvragen.** De technische privémeting is 3/3 compleet; de inhoudelijke uitkomst is 1/3 bruikbaar. Dit is geen oordeel over alle CFO-routes of gewone accounts. De oude 8a8-meting (capture 3/3, inhoud 1/3 NOT_ACCEPTED) blijft apart behouden.

## Scope en bewijs

- Productie-SHA: `cf39360aa7309ff703121e7670feb0c8f907b63a`. De zichtbare bestaande testaccount, eigen AAPL 4H Paper-bot en gekoppelde strategie zijn vóór de vragen opnieuw gecontroleerd. De gewone pagina is ververst. Eén consent werd actief om 2026-12-25 14:08:28.999 UTC. Daarna zijn exact de drie vastgelegde vragen eenmaal in één nieuw gesprek gesteld.
- QA-only exportworkflow: run `51797531433`, succesvol. Ciphertext ZIP SHA-256 `fea3b8edb5116aa2c88b03684948c06901d566af81fd61ad2b0e40af88b3fd27`; ciphertext JSON SHA-256 `8c48423750807cda0327e71e4bafa6e152a196ae418e6756437cc793901002e7`. De privédecoder controleerde sleutelbinding, SHA, lease en recordvolgorde: 3 runs, 33 events, alle capture-statussen `complete`.
- SDK-calls per beurt: 2 / 2 / 6. Het zichtbare modelantwoord, de serverterminal en de DOM-receipt zijn afzonderlijk vergeleken. Verborgen modelredenering is niet gemeten. Geen feedbackklik, order, botactie of instellingenwijziging. De meting is via de UI gestopt en de account is afgemeld.

## Vierstapsmeetlat

| Beurt | 1. Vraag en context | 2. Data en contracten | 3. Zichtbaar AI-antwoord | 4. Eindresultaat |
| --- | --- | --- | --- | --- |
| Laatste botbesluit versus plan | **Geslaagd.** Model betrok de geselecteerde AAPL Paper-bot en de planvoorwaarde. | **Geslaagd.** `get_decision_history` leverde actuele eigen beslis-, plan-, strategie-, score- en botgegevens. | **Geslaagd.** Het zichtbare antwoord onderscheidde een `hold` wegens verouderde koers van de aparte scorevoorwaarde 61–75 tegenover laatst gelezen 40 en stelde geen uitgevoerde order voor. | **Geslaagd.** De server herschreef de formulering, maar behield dit onderscheid; servertekst en DOM waren bytegelijk. |
| Waarom dit bij opgeslagen handelsstijl past | **Geslaagd.** Het zichtbare modelantwoord behandelde profiel, swing/4H-stijl en het Paper-besluit. | **Niet vast te stellen als juist/onjuist contractoordeel.** `get_active_plan_and_strategy` las profiel, AAPL-plan, strategie, score en historie met `reference=previous_response`. De geselecteerde beleidscontrole registreerde `base.single_asset=false`, `base.projection_present=false`, `resolved.reason_eligible=false`, `page.reference_present=false`, `typed_current=false`; de overige predicaten waren `not_evaluated`. Dit bewijst de afwijzing, niet dat deze predicaten onjuist berekend zijn. | **Geslaagd binnen de zichtbaar gelezen feiten.** Het model legde de gematigde swing/4H-stijl en terughoudendheid bij score 40 en oude koers concreet uit. Dit is geen claim over verborgen redenering. | **Mislukt.** De server verving die uitleg door “Welke uitvoeringsdatum of welk uitvoerings-ID wil je voor deze bot laten controleren?”; de DOM toonde exact die servertekst. De vraag vroeg niet naar een uitvoering. |
| Huidige basisinleg van mijn strategie | **Mislukt in de zichtbare interpretatie.** Ondanks de geselecteerde AAPL-bot behandelt het antwoord “mijn strategie” als onbepaald. | **Mislukt.** De toolketen begon met brede persoonlijke context en setupinventaris; de inventaris- en latere planvraag hadden `asset=null`, terwijl de gelezen AAPL-strategie zelf een basisinleg van €400 bevatte. | **Mislukt.** Het model noemde wel €400 voor AAPL en €100 voor BTC, maar vroeg onnodig welke strategie bedoeld was. | **Mislukt als gebruikersresultaat.** De server publiceerde het modelantwoord bytegelijk; de DOM verschilde alleen door markdown-opmaak en was semantisch gelijk. |

## Geselecteerde bronmomentbeslissing in beurt 2

- De gekozen keten is `paper_history_policy` (beslissing 5) → `terminal_selection` (beslissing 6) → dezelfde gepubliceerde verduidelijking. De bron- en outputhashes en volgorde sluiten exact aan. Er is **geen** gemeten temporele vergelijking of claim/source-klokpaar: `policy_gate_no_temporal_comparison`, `temporal_comparison_performed=false`, nul `comparisons`.
- Eerdere `source_check`-observaties noemen onder meer `bot_decision_clock_mismatch`, maar bevatten geen daadwerkelijk vergeleken klokoperanden; daaruit volgt geen bewezen klokconflict. Het geselecteerde beleidsbesluit verklaart de eindverduidelijking. Het laat nog open waarom de huidige pagina-/referentiekoppeling niet voldeed, behalve de hierboven daadwerkelijk geëvalueerde predicaten.
- De eerste aantoonbare **causale omslag** in beurt 2 is de geselecteerde policy gate; de eerste bewezen **kwaliteitsfout** is de serververvanging met een niet passende uitvoeringsvraag. Of de policyberekening zelf fout was, blijft onbekend. Beurt 3 heeft daarnaast een zelfstandige context-/toolkeuzefout vóór de onnodige modelverduidelijking.

## Grenzen

De 3/3 complete capture bewijst de meetketen en de geselecteerde policyoorzaak voor beurt 2; zij bewijst geen tijdstempelmismatch. De huidige proef is gewone UI met één geautoriseerde testaccount, geen protected runner, holdout, 14+4-matrix of algemene productieacceptatie. De eigen UI-acties bevatten geen zakelijke uitvoering; een volledige business-state-diff is hier niet gemeten. Er volgt geen automatische reparatie of hertest.
