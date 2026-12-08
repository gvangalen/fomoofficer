# Fomo Officer

Fomo Officer is een platform voor planmatig traden. CFO is de persoonlijke coach in de web- en mobiele app. De publieke webapp staat op [fomoofficer.com](https://fomoofficer.com).

## Projectindeling

| Map | Inhoud |
| --- | --- |
| `backend/fomoofficer-backend` | FastAPI, achtergrondtaken en tests |
| `frontend/fomoofficer-web` | Next.js-webapp en de getrackte statische export in `out/` |
| `mobile` | Expo/React Native-app |
| `ops` | Productie-deploy, rollback en runtimebeheer |
| `docs` | Product-, agent- en operationele documentatie |

## Lokale controles

Vanuit de projectroot draait `pytest -q` de backendtests. In `frontend/fomoofficer-web` zijn `npm ci`, `npm run typecheck`, `npm run test:commands` en `npm run build` de relevante webcontroles. In `mobile` zijn `npm ci`, `npm run typecheck` en `npm run lint` beschikbaar. De exacte gates staan in `.github/workflows/ci.yml`.

Een merge naar `main` start eerst CI en daarna Auto Deploy. De release is pas bevestigd als de backend health en de frontend build-info dezelfde commit tonen. Zie [de migratie-inventaris](docs/operations/fomoofficer-migration.md) voor de huidige domein- en compatibiliteitsgrenzen.

De oude `tradamind.com`-webpagina verwijst tijdelijk door naar de nieuwe site. De oude API blijft bereikbaar voor oudere clients. Interne `TRADAMIND_*`- en `finn_*`-identifiers zijn nog compatibiliteitscontracten; verander die alleen met een expliciete datamigratie en clientovergang.
