# Fixed published QA import: operating contract

This one-time action loads only the two manifests already published in the CFO-quality feature, as bound by the exact source, batch IDs, public report digests and manifest digests in `ops/quality/import_published_cfo_reviews.py`. It imports grades and provenance; report bodies are ephemeral validation input. It never uses private captures or ordinary conversations.

## Trigger and release binding

The new workflow follows successful **default** Auto Deploy, under the same production-host concurrency lock. An exact literal plan must have changed against that deployed commit's first parent. Later ordinary commits with an unchanged plan do nothing. Both actual Actions actor fields must be the repository owner. A current-main, successful owner push-CI, latest successful default-deploy and normally verified public backend/frontend identity check occurs before transport and again immediately before the import. Server HEAD and canonical LAST_GOOD must match before and after the normal private settings/runtime selection. The existing runtime is required; no installation, reload, restart or flags change is permitted.

The Actions token has only contents/actions read. The established SSH key and pinned known-hosts remain solely inside Actions/server. Unknown/missing identities fail closed. There is no arbitrary path, URL, command, report, batch or HTTP import parameter and no automatic retry loop.

## Data and transaction

Four fixed bounded files are fetched from immutable Git objects, digest checked, transmitted with pinned-host SCP, and read from a private owner-only directory as regular owner-only nonlinked files. Both batches pass the existing validator before any database connection. Both imports and exact precommit case/provenance checks share one transaction. Batch digest conflict or second failure rolls back the first import. Same-digest replay is a no-op. Postcommit readback checks only these two exact batch IDs. The receipt is closed-schema and contains fixed aggregate counts, never report or conversation text. Private transport inputs are removed in the cleanup path; no broad path removal is used.

The expected result is 24/24 selected QA questions assessed and 23/24 all four correct (95.8333%). Understanding, sources and presentation each24/24; coaching23/24. There are95 PASS/1FAIL stage cells, which is not the whole-question denominator. One historical coaching FAIL is retained. Neither normal-user representativity nor a causal release comparison is established; evaluation-set fingerprints are absent.

## Validation and release boundary

New Ops code/tests only; application services, models, action authority, auth, clients and schemas remain byte-identical to0f458. Targeted actual-PostgreSQL tests cover atomic rollback, digest conflict, repeat idempotence, exact grades and the existing dashboard service's real projection. Offline runner tests cover trusted identities, newer deploys, public build shape, private runtime and closed receipts. Independent QA and Security/Architecture review the complete source and execution boundary before merge. Existing standard exact-head CI and default deployment are required. No model/provider/action-matrix rerun is added for this data-only Ops change.

Independent postimport QA audits the persisted aggregate receipt against the published case tables and the tested unchanged dashboard projection. Postimport DOM is not claimed unless separately observed. If import or readback fails, preserve the fixed error and stop; do not broaden inputs or suppress the historical failure.

A SQL commit can already have persisted if later readback, SSH receipt delivery or temporary-file cleanup fails. Such a workflow is RED and the result is unverified; it does not prove rollback. Stop, preserve the fixed failure and diagnose. No automatic retry occurs.
