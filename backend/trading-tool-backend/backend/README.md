# Fomo Officer backend

FastAPI-app, CFO-services, achtergrondtaken en tests voor Fomo Officer. De map heet tijdens de domeinmigratie nog `trading-tool-backend`: imports, scripts, CI, productie-deploy en QA verwijzen naar dit pad. Bestaande `finn_*` identifiers en databasecontracten blijven compatibel.

De Python-dependencies staan in `requirements.txt` in deze map. De repositoryroot definieert de geverifieerde backendtests via `pytest.ini`:

```bash
pytest -q
```

De actuele deploy- en runtimeconfiguratie staan in `ops/deploy/` en `.github/workflows/`. Gebruik die bronnen voor productiecommando's; historische voorbeelden voor SQLite, Docker of losse repositories gelden niet voor deze installatie.

Zie `docs/agents/FINN_RELEASE_PROCESS.md` voor de releasegrens en `docs/operations/fomoofficer-migration.md` voor de naam- en domeinmigratie.
