# Admin overview cleanup

Scope: reversible removal of inactive ordinary accounts from the admin overview. This is not account erasure. No existing production account was archived or removed during implementation.

## Behavior

The web overview initially displays regular email addresses. Reserved `.example`, `.invalid` and `.test` addresses have their own view; all nonarchived accounts and archived accounts are also available. Classification is a display filter only, never archive authorization. Real addresses used for tests are not guessed from names or `qa` substrings.

An admin can select **Uit overzicht verwijderen**, enter the matching email address, and archive a blocked ordinary account. Self, admin roles, fixed QA/Build fixture IDs/markers/emails and accounts with current broker credentials, active bots or unfinished processing are refused. Existing user, trading, chat, diagnostic and audit records remain. Archive/restore events record actor and target IDs without private conversation data.

Archiving revokes refresh, reset and verification credentials atomically. Archived users cannot be activated via the admin patch or public email verification; pending email verification is durably blocked. Restore clears archive metadata only and never enables access. A separately requested block of an unexpectedly active archived account remains possible.

This is list cleanup, not a trading-quiescence guarantee. The shared active-work definition is also used for list visibility and warnings: if an already-authorized in-flight writer later produces active data, the archived account resurfaces, including through the regular/test-address filters. There are no changes to trading writers, order execution or automatic bot shutdown.

## Schema and deployment

Additive migration: `2026_12_24_admin_user_archive.py`, two nullable User columns and an archive index. Existing deployment migration sequence applies it before the new application starts. Applying it twice was tested in an isolated local PostgreSQL database.

No release, production cleanup or production browser validation is part of this implementation. Migration rollout and deployed runtime acceptance remain future release gates.

## Validation

- Build:65 targeted archive/admin/privacy/auth/CSRF/security/account-deletion tests passed.
- Build: opt-in real local PostgreSQL lifecycle integration passed, including idempotent migration, preserved user/usage records, credential revocation, all four list views/legacy visibility after a late bot write, restore inactivity, unsettled-order refusal and authoritative archived-vs-normal verification.
- Independent Security:28 targeted tests plus an independent isolated PostgreSQL rerun passed; no scoped source blocker.
- Independent QA:43 targeted tests plus2 existing overlay tests passed; no scoped source blocker. New confirmation reuses the established focus/keyboard/scroll-lock overlay.
- Frontend:typecheck, i18n lint, i18n tests, command tests, proposal tests, audit and production build all exit0. Generated exports are not included in this source change.
- No production accounts, orders, messages, settings or protected fixtures were modified. No physical device/browser acceptance or full CI result is inferred.

## Repeat the PostgreSQL test

`pytest -q backend/fomoofficer-backend/backend/tests/test_admin_user_archive_postgres.py` runs only with `ADMIN_ARCHIVE_TEST_DATABASE_URL` set to an explicit disposable local asyncpg URL. It rejects nonlocal hosts and database names without the `admin_archive_` prefix. Provision a fresh empty database and remove it after the run. Without the URL the integration test is skipped; ordinary unit/security tests remain available.
