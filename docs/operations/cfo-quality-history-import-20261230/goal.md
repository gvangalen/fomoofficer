# CFO-quality historical QA import

Status: CLOSED — ACCEPTED_PERSISTED_HISTORICAL_IMPORT_SCOPED. See terminal-verdict.md and release-proof.json.

User requests importing existing QA assessments into CFO-quality. Baseline main/live: `0f45863f450199eedbe44e1e9cda4f9dce40abac`.

Only two already prepared, independently audited published manifests are eligible: qa-live12-114ede and qa-live12-9972afe, with their exact sanitized public report digests. Total 24 selected questions, 24 fully assessed, 23 all-four PASS, 95 PASS and one FAIL across 96 stage cells. The coaching FAIL remains. Dates have day precision; no physical midnight clock is claimed. Historical QA is not a representative sample of normal production users. Evaluation-set fingerprints are absent, so no release-improvement comparison is justified.

Build will add a fixed, append-only, atomic, idempotent Ops import for those two batches, reusing the existing validator and importer. No API mutation endpoint, model, answer, action authority, user/account/bot/plan/strategy, capture or client change. No raw conversations/private exports are imported. Sanitized reports are ephemeral digest-checking inputs, never report-body storage.

QA independently checks original published case tables, local rollback/idempotence/aggregate tests, and the final actual persisted aggregate/dashboard projection. Security and Architecture independently review the constrained workflow, trusted release identity, pinned SSH host, private temporary bundle and safe receipt. Production import is blocked until local gates, source/PREEXEC reviews, exact CI, standard Auto Deploy and all release identities agree. A one-time marker enables only this reviewed fixed plan after default Auto Deploy; later releases do not reimport.

Acceptance: exactly two immutable batches/24 cases in their QA dataset, original FAIL preserved, 24/24 coverage of selected QA questions, 23/24 all-four (95.8333%), stages 24/24 except coaching23/24, and safe aggregate readback. A repeated identical import is a no-op; any conflict/second-batch failure rolls back the transaction. No generic arbitrary import trigger or production business writes.

Independent live verification scope will be stated precisely: actual persisted/read projection, and actual DOM only if independently observed. No broad CFO-quality or logout/auth-session claim.
