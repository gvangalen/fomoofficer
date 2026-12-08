# Fomo Officer web

Next.js-webclient voor Fomo Officer, met CFO als assistent. Deze map heet tijdens de domeinmigratie nog `trading-tool-frontend`: CI, de Oracle-deploy en de beschermde QA gebruiken dat pad. De package-identiteit is `fomoofficer-web`.

## Lokaal werken

Vanaf deze map:

```bash
npm ci
npm run build
npm run typecheck
npm run lint:i18n
npm run test:i18n
npm run test:commands
npm run test:proposals
```

De statische export in `out/` is onderdeel van de bestaande deploy en wordt mee gecommit na een bronwijziging. Gebruik de workflows in `.github/workflows/ci.yml` en `.github/workflows/deploy.yml` voor de actuele kwaliteits- en releasegrenzen.

Zie `docs/operations/fomoofficer-migration.md` in de repositoryroot voor de domein- en padmigratie. Het bestaande native app-ID blijft bewust compatibel met geïnstalleerde versies.
