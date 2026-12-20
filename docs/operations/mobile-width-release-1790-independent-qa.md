# Onafhankelijke post-deploy QA — mobiele breedte PR #1790

Gemeten 2026-12-20T09:06:26Z. Doel `docs/operations/mobile-width-release-1790-goal.md`. Geen protected FINN-runner, sealed matrix, gewone-account-write, order, botactivatie, import, rapportgeneratie of nieuw CFO-bericht.

## Identiteit en bron — PASS

- `origin/main` is exact `f5f3bfa73d817a757cbe84a5e07fb313f43026ff`.
- Publieke backend `/api/health`: HTTP 200, status `ok`, nested `build.commit_sha` exact die SHA, buildtijd 2026-12-20T09:03:10Z.
- Publieke frontend `/build-info.json`: HTTP 200, dezelfde SHA en buildtijd.
- De `mobile` Git-tree van mergecommit `f5f3bfa73` is exact gelijk aan bevroren PR-head `3b0431d62` (tree `d35a28902293fcee562c2fba3c20e9138c45e27f`). De backend-, frontend- en ops-trees zijn exact gelijk aan baseline main `2157f784`; alleen vier mobiele bronbestanden en twee QA-evidencerapporten verschillen. Geen nieuw action/providercontract in deze merge.
- Volgens status/goal zijn exact-head CI50603217709, main CI50604345420 en Auto Deploy50605148453 succesvol; deze workflowresultaten zijn Build-handoff, niet door deze QA-run opnieuw uitgevoerd.

## Layoutbewijs — PASS binnen gemeten scope

- Eerder onafhankelijk op bevroren applicatiebron `2f0a724b8` met echte geïsoleerde lokale API: 24 screenshots op 320 en 390 px over Portfolio, Analyse, Bots, Plan, CFO, Rapporten, Strategieën, Profiel en vier Admin-tabs. Op de geteste pagina's was `html.scrollWidth == body.scrollWidth == innerWidth`. De 44 px Werkwijze-schakelaar op Portfolio toonde/verbergde zijn stappen. Bronrapport `/tmp/mobile-full-width-layout-qa-2f0a724b8.md`, SHA256 `2d4f0a5aa2012f44187bf01fc7e2fb516470b93181377d3f7fea1ed2725116f5`.
- Een optionele onafhankelijke Device Hub-lezing op de fysieke gepairde iPhone 17 Pro toonde de geïnstalleerde Fomo Officer-app met bestaande sessie op Mijn plan in portretstand. QA kon tabs niet betrouwbaar bedienen: twee coordinate-clicks gaven `noWindowsAvailable`, terwijl screenshots bleven werken. Daarom is de brokerkolomtabel op het fysieke toestel niet door QA zelf bevestigd.
- Build's afzonderlijke installatie- en door gebruiker begeleide observatie meldt drie brokerkolommen en complete bedragen zonder horizontaal scrollen; dit is aanvullend menselijk bewijs en is niet als onafhankelijke QA-metingen gelabeld.

## Grenzen

- Lange echte Live-holdings ontbraken in de lokale disposable account; de fysieke brokerweergave is alleen door Build/gebruiker gezien.
- Native landscape, vergrote tekst, andere toestellen, store-build en Live financiële acties zijn niet getest.
- De eerdere afzonderlijke CFO-coaching NOT_ACCEPTED-uitkomst (39 pass, 6 fail, 1 historische provenance onverified) is door deze mobiele layoutrelease niet veranderd.

## Scoped verdict

**ACCEPTED voor de afgesproken release-identiteit, ongewijzigde codegrenzen en eerder onafhankelijk gemeten 320/390 px-breedteverbetering.** De fysieke brokerkolommen hebben aanvullend Build/gebruiker-bewijs maar blijven buiten een onafhankelijke native QA-PASS. Geen productdefect in deze afgebakende layoutrelease aangetoond.
