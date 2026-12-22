# Onafhankelijke begrensde iPad-release-QA — 2026-12-22

## Verdict

**ACCEPTED_SCOPED** voor release-identiteit, geaccepteerde lokale iPad-layout/keyboardbron en installatie-identiteit van de iPhone-testbuild. Exacte live/main SHA: `0872351ab93a11086782b962f3eed0707bca6c86`. Er is **geen** productie-account, beschermde FINN-runner, chat, order, bot, instelling of andere businesswrite gebruikt. Dit oordeel is geen productie-inhouds- of volledige fysieke apparaatacceptatie.

## Onafhankelijk gemeten

- `git ls-remote origin refs/heads/main` gaf exact `0872351ab93a11086782b962f3eed0707bca6c86`. De mergecommit heeft dezelfde volledige treehash `76dc1f664bcc1b0675e58d370db2c4030ef4b8ef` als de geteste PR-head `63837535e43c60c318af2be2d10b0dbd93cc123d`.
- GitHub Actions REST: [PR CI 51156600598](https://github.com/gvangalen/fomoofficer/actions/runs/51156600598) voltooide met `success` op de PR-head; [main CI 51160402656](https://github.com/gvangalen/fomoofficer/actions/runs/51160402656) voltooide met `success` op de exacte main SHA. In beide runs waren alle vijf jobs `success`: backend-tests, frontend-quality, mobile-quality, security-baseline en workflow-validation. De laatste [Auto Deploy 51163177392](https://github.com/gvangalen/fomoofficer/actions/runs/51163177392) was `completed/success` op dezelfde SHA. De recente CI/deploy-runlijst toonde geen nieuwere pending run.
- TLS-gevalideerde `curl` naar [backend health](https://fomoofficer.com/api/health) en [frontend build-info](https://fomoofficer.com/build-info.json) gaf beide HTTP 200, SHA `0872351ab93a11086782b962f3eed0707bca6c86` en buildtijd `2026-12-22T20:34:34Z`; backend gaf `status=ok`, `app_env=production`. Onafhankelijk gelezen rond 20:38 UTC. Python's lokale CA-bundle kon deze host niet valideren; `curl` met normale systeemvertrouwensketen slaagde zonder `-k`.
- De main mobile treehash `3fd252a5c4912d90540de893616eeb2d89563d7b` is identiek aan de vastgelegde applicatiecommit `09ed84f6a` en `source-parity.json`. Tegen de lokaal geaccepteerde iPad-bron `eb79453b1` verandert alleen `mobile/app.json` `ios.buildNumber` van 2 naar 3. Backend, frontend, ops en `.github` blobtrees zijn exact gelijk aan base main `2d8951faf3de2145ce979e2b6767bb1d5515693e`. De evidencebranch bevat alleen extra documentatie en heeft een schone werkboom.
- De retained onafhankelijke native rapportinhoud is bytegelijk aan de gecommitte `local-independent-qa.md` (SHA256 `267fca214e30abe79f5afc787d4a93ae1ed955f020d479530241adce57087566`). Op de finale bron waren iPad Analyse-longscroll, Plan/Bots portrait en landscape, en portrait/landscape softwarekeyboard plus uniek assistantantwoord geslaagd; de SE-regressie slaagde. De eerdere rode Plan-wrap en nulhoogte-keyboardproeven blijven apart bewaard.
- De gesigneerde development IPA `/tmp/mobile-ipad-release-20261222/export/FomoOfficer.ipa` heeft onafhankelijk gemeten SHA256 `b91f717e5283b27b86efb4338c97c573e481a8098533fb88a6af8b12923e210a`, gelijk aan het Security-binaryrapport. Een eerdere eigen read-only `devicectl device info apps`-controle op de aangesloten fysieke iPhone vond `com.fomoofficer.app` versie `1.0.0`, bundle version `3`, gelijk aan de gesaneerde installatiegegevens. Dit bewijst installatie-identiteit, geen scherminteractie of sessie.

## Grenzen

- Geen zelfstandige fysieke iPhone-schermnavigatie of functionele iPad-hardwaretest. Een geïnstalleerde/gestarte app is geen bewezen gebruikersflow.
- Floating/Split View rond de responsive grensbreedtes, floating/split keyboards, andere iPad-formulieren met keyboard, Store-distributie en APNs bleven buiten scope.
- Geen productiechat of FINN-inhoudsmatrix; de afzonderlijk open brede CFO-inhoudskwesties worden niet door deze client-release geaccepteerd. Geen Live broker, orders, profiel- of accountmutaties.
- De lokale native tests gebruikten wegwerpdata; financiële waarden, connected Live data en complete rapportinhoud zijn niet geaccepteerd.

## Bewijsankers

- QA-goal: `docs/operations/mobile-ipad-release-20261222/qa-goal.md`
- Lokale onafhankelijke native QA: `docs/operations/mobile-ipad-release-20261222/local-independent-qa.md`
- Bron- en binairevidence: `docs/operations/mobile-ipad-release-20261222/source-parity.json`, `binary-proof.json`, `iphone-installation.json`, `security-binary.md`
- Eigen predeploy bron-/apparaatcontrole: `/tmp/mobile-ipad-native-20261222/independent-release-source-qa.md`
