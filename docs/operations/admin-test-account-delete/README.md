# Permanent removal of disposable test accounts

The user explicitly requested permanent removal, superseding the earlier draft archival implementation. There is no archive endpoint, archive schema migration or restore action in this final change.

## User behavior

The admin overview defaults to regular addresses; Test addresses and All accounts remain available. Reserved `.example`, `.invalid` and `.test` domains identify the limited test-account cleanup scope, not a guess based on a `qa` substring. A blocked ordinary test account has **Definitief verwijderen**. The modal uses the existing accessible overlay, requires the email address and a separate permanent-deletion acknowledgement, and disables dismissal while the request runs.

Deletion physically removes the User and supported linked chat/Paper records. It cannot be undone. Cost accounting remains with user_id and the test-email snapshot cleared; an actor-owned admin event records the deleted target ID. This is not a general customer-data erasure endpoint or a promise to purge unknown legacy orphan data.

## Boundaries

- Admin-only existing authentication/CSRF path; strict confirmation body, no force flag.
- Refuse self/admin/fixed protected fixture IDs/markers/emails, ordinary real addresses, active accounts and unexpired/unknown active QA leases.
- Refuse credentials, Live evidence, active bots, unsettled orders, incomplete runs/executions and nonterminal/leased dispatches. Terminal failed dispatches use the actual repository `terminal_failure` state.
- Lock User and all target-owned rows before checking inbound references. Check CASCADE and SET NULL relationships, composite ownertuple links, and exact ownerless chat/dispatch leaves. Cross-owner, NULL-owner, RLS, unsupported dependency and orphan shapes fail closed with rollback.
- Native FK handling plus a small explicit owner-scoped legacy Paper cleanup order; no constraint alteration or generic delete-every-user_id-table loop. Unknown no-FK cash-transfer data is refused.
- Relevant rules and row/statement triggers, including empty cascading/SET NULL children and the explicit audit INSERT, are checked before mutation.
- Limits:180 tables,400 FK edges,5000 affected rows including ownerless leaves,20-second application budget,1.5-second lock timeout and5-second per-statement timeout.

No production account, order, message or fixture was changed during this task. No release or browser acceptance is implied by local source checks.

## Validation

- Build:39 targeted deletion/admin/privacy/security/CSRF tests passed.
- Build:25 actual PostgreSQL adversarial cases passed: physical used chat/Paper deletion, costs/audit, protected financial state, illegal cross-owner CASCADE/SET NULL links, RLS, rewrite rules, DELETE/UPDATE/INSERT trigger side effects, unsafe cost/FK/loose ownership forms, completed terminal_failure and retained leases, and a concurrent foreign-owner FK insert that waits then fails after deletion.
- An additional empty schema-only clone of the existing local canonical PostgreSQL schema passed physical deletion of a synthetic used chat/Paper account with a terminal failed dispatch; other users and anonymized costs were preserved. No source database records were copied.
- Independent Security repeated25 PostgreSQL cases and28 targeted unit/privacy/CSRF tests and reviewed the final source. Independent Architecture cleared the bounded ownership/cascade contract. Independent QA repeated all25 PostgreSQL cases and28 targeted unit/API/privacy/CSRF tests, including its original audit-INSERT exploit probe; no source blocker remains. Browser/deployed acceptance remains untested.
- Seven frontend gates passed; focused i18n/build were repeated after the final copy correction. The generated static web export is included for deployment, as required by the existing frontend CI/deploy contract.

The initial PostgreSQL attempt caught an asyncpg internal-char catalog mismatch; fixed by an explicit text cast. A later test fixture attempted an FK-invalid owner mutation; it was replaced with a legal cross-owner reference so the guard is actually exercised. Earlier failed evidence remains private and is not reported as passing. The original archive reviews do not apply to this permanent-delete implementation.

## Repeating local PostgreSQL tests

`pytest -q backend/fomoofficer-backend/backend/tests/test_admin_user_delete_postgres.py` requires `ADMIN_DELETE_TEST_DATABASE_URL` with a fresh disposable local asyncpg database named `admin_delete_*`. The fixture resets its public schema and refuses other host/database names. Without that explicit URL it is skipped. Never point it at an ordinary development or production database.
