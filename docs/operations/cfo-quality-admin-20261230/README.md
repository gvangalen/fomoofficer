# CFO-kwaliteit — phases 1–3

The initial build-and-test task was local only. The user has now explicitly authorized merge, production deployment and independent admin UI QA in the [active release goal](release-goal.md). Current integration uses definitive main e6ca9391443198b9d1eef1a68607c241ae31de15; its existing plan-copy rights and safety controls are retained. Historical local evidence below is not a production verdict.

## What the admin sees

AI-beheer has separate Overzicht and CFO-kwaliteit tabs. The existing overview remains independent. CFO-kwaliteit separates registered FINN-V2 technical runs from historical QA and synthetic grades. Normal traffic has no automatic content grades; missing evidence stays UNKNOWN. Run completion is not a successful quality grade. Default technical population may include QA traffic and excludes pre-admission rejects/other legacy/background AI paths; it is not every real-user request.

Four stage cards, whole-question success, assessed coverage, confirmed success in the selected set, fixed reasons, case details, ISO-week UTC trends and release rows all display counts/noemers. Whole-question quality uses only fully assessed PASS/FAIL questions; unknown/N_A remain separate and selection coverage stays visible. First observed failure is not proven root cause. Descriptive comparison requires the same explicit evaluation-set digest, rubric, method and dataset; otherwise comparability is unknown. Historical day precision is shown as a day, not an actual midnight observation.

## Minimal technical registration

Reuse existing durable finn_v2_runs statuses/timestamps; do not create a duplicate event queue or recorder on the answer path. One nullable quality_metadata_json column records schema, server-recorded intake release SHA and configured Main model ID in the existing create write. Caller-supplied metadata is ignored. There is no additional await/database write or provider call. Configured model is not actual-invocation evidence. Historical rows are not backfilled. No message, answer, profile, source value, workspace/client payload, raw runtime state or hidden reasoning enters the new admin projection. Publication parity/client receipt/actual UI observation remain UNKNOWN on technical runs without independent evidence.

Migration2026_12_30_finn_v2_cfo_quality.py must run before the new ORM starts. It is registered in the existing controlled deploy sequence and required columns/indices are checked by canonical schema health. Old app writers tolerate the nullable expansion. No destructive downgrade or rewriting historical run rows.

## Published QA import

Only an offline operator CLI is provided: `python -m backend.scripts.import_cfo_quality_reviews --manifest FILE --report FILE` from the backend working directory with its explicitly configured local database. There is no HTTP import/grade mutation route. Both files must be regular bounded files; duplicate JSON keys/extra fields/invalid dates/statuses/reasons fail validation. Report bytes must match the declared SHA256. The operator is responsible for selecting the published sanitized report and its immutable evidence commit. No report body is saved. Imports are digest-idempotent, revisions append-only with stable case inventory, observation date and evaluation-set lineage.

Two real historical manifest examples contain only A1–D3 identifiers/statuses/fixed reasons:114ede (48/48cells,12/12wholequestions) and9972afe (47/48cells,11/12wholequestions). They derive from explicitly published sanitized independentQA reports with matching immutable commit+reportdigest. These are historical fixed-QA matrices, not synthetic sample numbers or current production scores. Their evaluation-set equivalence is unproven, so the dashboard does not claim a comparable release improvement. No raw capture/key/financial text is included in those manifests.

## Access, bounds and retention

All three GET endpoints under `/api/admin/cfo-quality` use the existing server-side admin dependency. Users403/anonymous401; invalid filters422; database/budget unavailability503 with fixed sanitized error. UI retires stale cases when filters or rights change. No account/plan/trading action or judge/capture grant is added.

Max1000cases/import,100cases/page and10000offset; review work is checked in SQL before materialization (max200batches/5000cases/8MiB). Exceeding a budget is explicit unavailable, never silently truncated scores. QA case pagination is database-side. Existing retention redacts run provenance after90days and tombstones expired QA case payloads even when a newer revision references the parent. Expired detail is unavailable immediately by age. Minimal lineage headers may survive only to preserve active revision links; no expired case payload is retained. The metadata-only90day dashboard is this MVP; twelve-month aggregate archival belongs to phase5 and is not claimed implemented.

No new private-conversation archive, production content sampling, model judge, automatic alert/rewrite/control loop, QA fixture access or permanent diagnostic activation. These are excluded future phases.

## Validation

Root records exact combined full-backend, seven web gates, migration validator, own-loopback PostgreSQL, actual local HTTP admin/user authorization and browser tests in the task artifacts. Independent QA owns the acceptance verdict; Security/Architecture source review is separate. All historical failed intermediate probes are retained. Nothing here is an authenticated production or broad coach acceptance claim.

## Final local result

Independent QA: **ACCEPTED_LOCAL_SCOPE** on application `1b026efd8af97b166b5bc4fa442dcb38215d5236`; [report](independent-local-qa.md), SHA256 `af564379dd0cccfdd446c47d24f60d5f87f14f5c1400ac59381b0ab9c1384dd5`. [Security/Architecture](security-architecture-review.md): NO_BLOCKER_SOURCE_SCOPED. Full11736/105skips plus separate owning102/realPG; seven web gates PASS. Actual local auth/API/imports and narrowly scoped Redis/Celery terminal-row replay PASS. The last two-wrapper responsive fix changes no backend/Ops bytes; measured NL mobile width390/390. Supplementary DE mobile dimensions were not measured after the existing auth limiter; no guard bypass or reset. No production/provider/content acceptance or deployment. Local resources stopped, own synthetic sessions revoked, volumes retained.
