# Onafhankelijke iPad-layout-QA — 22 december 2026

## Oordeel

**ACCEPTED voor de gemeten pagina-, scroll- en chattoetsenbordlayout op commit `eb79453b17ff6ad1d77d252383a0b391aaa64162`.** Dit is lokale simulator-QA; geen productie- of backendacceptatie.

## Eigen bron- en beeldcontrole

- `supportsTablet: true`, iPad-oriëntaties en Xcode device family 1,2 zijn aanwezig. `useWorkspaceLayout` gebruikt vensterbreedte; telefoonlayout blijft onder 720 punten, kolommen beginnen vanaf 1000 punten.
- Op de eerdere native `299526830`-build zag ik een concrete Plan-fout: Setup en gekoppelde Strategie waren in iPad portrait letterbreed. De gerichte `eb79453b1`-fix beperkt `flexWrap` tot kolommodus en geeft de items in éénkolomsmodus 100% breedte.
- Eigen inspectie van het finale portrait Plan-beeld toont de gekoppelde strategie weer leesbaar over de kaartbreedte; XCUITest mat 661 pt item binnen 744 pt appvenster. Eigen inspectie van het Analyse-eindbeeld toont de forward-return-tabel, laatste rij en globale composer zonder afsnijding. Eigen inspectie van het landschapbeeld toont de botdetails binnen het appvenster; de ene fixturebot bezet één van twee kaartkolommen.
- Eigen inspectie van volledige portrait- en landscape-screenshots toont het werkelijke iPad-softwaretoetsenbord met de composer erboven en binnen vensterbreedte. De portrait-antwoordscreenshot toont het unieke nieuwe assistantantwoord. Het landscape-antwoordscreenshot uit `app.screenshot()` is deels afgesneden door de simulatorcapture, maar de XCTest-AX-assertie vond het unieke antwoord zichtbaar; het volledige `XCUIScreen.main`-beeld bewijst de keyboardgeometrie onafhankelijk van die capture.

## Testresultaten

| Lokale native XCUITest | Resultaat |
| --- | --- |
| iPad mini: Analyse lange pagina inclusief laatste forward-return-rij | PASS, 65,620 s |
| iPad mini: Plan gekoppelde strategie en Bots onderste acties | PASS, 63,251 s |
| iPad mini: landscape Plan/Bots | PASS, 80,205 s |
| iPhone SE: Plan/Bots regressie met strategiebreedte | PASS, 92,627 s |
| iPad mini portrait: zichtbaar softwaretoetsenbord, composer erboven, unieke chatrespons | PASS, 66,728 s |
| iPad mini landscape: zichtbaar softwaretoetsenbord, composer erboven, unieke chatrespons | PASS, 69,680 s |

De oude `299526830` Analyse-scroll-FAIL en Plan portrait-bevinding blijven als eerdere rode evidence bewaard. De finale harnasproef gebruikt dezelfde doelankers en scrollbudget, maar swipet langs de vrije zijgutter zodat de interactieve grafiek de verticale swipe niet onderschept. Er zijn geen doelasserties verwijderd.

## Grenzen

- De nieuwe keyboardtests vereisten eerst een zichtbaar `XCUIKeyboard` met hoogte >100 pt en controleerden daarna `composer.maxY <= keyboard.minY + 1`; de eerdere nulhoogte-proeven blijven als rode evidence bestaan en zijn niet als PASS herlabeld.
- De gemeten portrait/landscape-vensters waren 744 en 1133 punten breed. Floating/split vensters op grensbreedtes rond 720/1000 en fysiek iPad-apparaat zijn niet getest.
- Scherminhoud komt van lokale wegwerpdata; financiële juistheid, Live-acties, orders, productie, andere iPad-sheets met toetsenbord en volledige desktoppariteit vielen buiten deze layoutproef.

## Bewijs

- `/tmp/mobile-ipad-native-20261222/ipad-final-pages.log` en `.xcresult`
- `/tmp/mobile-ipad-native-20261222/se-final-plan.log` en `.xcresult`
- `/tmp/mobile-ipad-native-20261222/ipad-final-keyboard.log` en `.xcresult` (2/2 tests, geen failures)
- Volledige keyboardbeelden en antwoordcaptures in `/tmp/mobile-ipad-native-20261222/ipad-final-keyboard-export/`
- Geëxporteerde eigen screenshots in `/tmp/mobile-ipad-native-20261222/qa-final-export/`
- Bronreview: `/tmp/mobile-ipad-layout-20261222-source-qa.md`
