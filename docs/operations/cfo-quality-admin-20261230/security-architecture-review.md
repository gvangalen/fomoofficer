# Independent Security / Architecture source review — CFO quality phases1–3

Verdict: **NO_BLOCKER_SOURCE_SCOPED** on the exact15production/operations file hashes recorded in `/tmp/cfo-quality-security-source-hashes.json`. Baseline79a60e6eb94ff7fb8047e8abd565fb066a44a6b3, mutable isolated worktree `/Users/gvangalen/.codex/worktrees/cfo-quality-admin-20261230/fomoofficer`. Hashes were stable throughout the final test run. This is not whole-feature QA, authenticated production acceptance, provider proof or deployment authorization.

## Checks actually performed

Read applicable AGENTS/Security/Architecture docs, active goal and approved plan. Inspected new schemas, closed metric functions, admin service/API, metadata intake, offline importer/expiry command, migration/schemahealth/deploy registration and existing run retention.

- Independent final owning slice: **78 passed /0failed /0skipped**,24warnings,2.06s. Includes real PostgreSQL12cases on the explicitly authorized loopback57721/cfo_quality_test lab; only random disposable test schemas were created/dropped. Lab connection value loaded from the mode600 file only into RAM, never printed.
- Additional isolated ASGI security probe:12checks PASS. Three ordinary-role endpoints deny403 before DB dependency/query; anonymous denies401 before DB; six malformed/filter/cohort cases reject422 beforeSQL; database exception is rolled back and exposed only as fixed503code; inspected executed query is scalar metadata rather than message/response/state payload.
- Additional workload probe:4boundary cases PASS.200batches/5000cases/8MiB is accepted; each boundary overflow refuses before payload materialization. Review cases use SQL LIMIT/OFFSET and LATERAL projection rather than fetching all cases for a page.
- Forged caller metadata probe PASS: server intake discards supplied private/envelope values and writes only trusted schema/intakeSHA/configuredMainmodel. Actual model remains unknown. FINN_RESPONSES_CHAT_MODEL is the correct configured Main variable; conflicting old component variable is ignored.
- AST boundary proof:34 existing non-retention FinnV2RunService methods and7 existing non-create repository methods are unchanged. Only intake metadata and quality-retention methods change in those components; no coach routing/answer/tool/action/publication implementation changes.
- `validate_finn_v2_migration_plan` PASS and `bash -n ops/deploy/deploy_env.sh` PASS.

## Security findings closed during review

An initial broad replacement broke the trace-retention import and caused an IndentationError. Exact original FinnV2RunTrace import restored; current modules/tests compile/pass.

The first retention version only deleted old leaves, retaining old case payload behind a newer revision. Current code tombstones every expired case payload independently of lineage and permits only that precise expiration transition through the immutable trigger. A real PostgreSQL old-parent/new-child regression proves casesJSON is cleared and detail unavailable; lineage stub remains only while required. Recent review mutation/deletion is rejected. Run metadata is cleared after90days by the existing retention path; transcript retention isn't extended.

The first metadata CHECK could accept wrong JSON primitive types. Current DB constraints reject absent/wrong schema, extra private keys, booleanmodel and numericSHA while preserving historical NULL metadata. Replay is additive/idempotent and preserves existing row xmin/content.

The first configured model variable pointed at another component. Current source uses configured Main variable explicitly; it does not claim observed SDK/worker model. Historical values remain unknown. Dayprecision now requires canonical UTCmidnight, preventing offset-induced review-date bucket shifts; nonzero-offset day input is rejected rather than promoted into another date.

## Confirmed architectural boundaries

Admin reads remain behind shared strict admin authorization. Only explicit allowed scalars/finite values are projected; no message, policy, response, context, contract state/projection or trace payload is returned. Runtime technical traffic is labelled registered FINN-V2, not all AI requests or a representative production cohort. Normal run completion does not generate semantic/UI PASS; publication/receipt/DOM remain separately unknown when not measured.

New storage adds a nullable technical envelope in the existing runINSERT, no extra request-side await/DBinsert, queue or judge. New migration is registered before startup and required schemahealth covers the runcolumn and reviewtable fields/index. New ORM must not start on the old unexpanded schema; nullable additive migration retains old-code tolerance. Review importing is offline-only, closed typed input, actual supplied report digest validated, bounded manifests, no raw report content persisted, append-only/digest-idempotent with revision/set checks and unique successor protection. No HTTPimport or privatecapture/decrypt capability is added. A declared QA method is operator-supplied provenance, not a new independent-model evaluator or cryptographic reviewer attestation.

Step/whole-question denominators, UNKNOWN/N_A, first-observed-failure distinction and honest empty states are deterministic. Missing inputs do not become success. Review workload is explicitly bounded; if exceeded, service returns a fixed unavailable response rather than silently truncating scores. The current immutable revision lineage can retain only expired metadata stubs, not old case payloads.

## Remaining verification boundaries

Root still owns full combined backend/client checks and local end-to-end/worker compatibility evidence; separate QA owns dashboard behavior and source-data adjudication. This scoped review does not certify every legacy SQL fixture, actual production migration, every FINN entrypoint, provider behavior, a representative user-content sample or live correctness. Phase4 sampling/modeljudging, transcript collection, capture-role/TTL changes and output rewriting are absent and remain outside authorization.

The original design report and rejected intermediate observations are retained. The standalone ASGI helper first failed because no synthetic JWT secret was set; it was corrected by generating only fresh in-memory synthetic secrets, then all12checks passed. This was a local harness setup gap, not an auth bypass or production probe. No protectedfixtures, sealedQA, privateexports, real credentials, production/account/business data or provider calls were inspected or used. No product/test files were edited by this review. All probe processes completed; the parent's test PostgreSQL remains parent-owned.

Evidence files: `/tmp/cfo-quality-security-final-targeted.log`, `cfo-quality-security-source-hashes.json`, `cfo-quality-security-endpoint-proof.json`, `cfo-quality-security-budget-proof.json`, `cfo-quality-security-runtime-boundary-proof.json` and the design report, all under `/tmp`.

Final freeze correlation: backend's20-file freeze manifest is `/Users/gvangalen/.codex/artifacts/cfo-quality-admin-20261230/backend-source-freeze.json`, SHA256c98128b4e695f5fe50a86d4beef4bd06f419f0338924afb857a3820e738f6e0b. Independently rehashed all15reviewed production/operations files after that notification: every hash still exactly matches this review's manifest. Backend's102owning tests are a separate Build result; the independent78test result above is not relabelled102.
