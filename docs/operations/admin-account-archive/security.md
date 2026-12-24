# Admin account archival — independent Security review

Verdict: NO_BLOCKER_SOURCE for the explicitly reversible admin-list cleanup scope, after closing the verification reactivation defect. This is not permanent deletion, trading quiescence, deployment or production acceptance.

Reviewed: admin-only archive/restore and filters; typed email confirmation; protected/self/admin guards; two metadata columns and additive migration/deploy entry; atomic credential revocation and actor-owned audit event; inactive restoration and admin-patch prohibition on reactivation; public verification issuance and authoritative activation update; fail-visible attention state in paged and legacy lists.

Earlier P1 is closed: archived pending users cannot receive new verification issuance and the authoritative activation UPDATE requires archive IS NULL. Archiving pending owners also sets the existing durable verification block, preserved during Restore.

The concurrency boundary is explicitly list-only: archival does not stop or serialize trading. Shared active-work predicate refuses currently busy accounts and resurfaces any archived owner with later active/auth/trading state, including in the regular view regardless of reserved test domain. No broad trading-safety claim is made.

Independent checks performed:
- Source review of latest dirty worktree, including integer-normalized protected fixture ID comparison, admin/auth/CSRF boundaries, no DELETE in product code, and unchanged preservation of account/trade/evidence records.
- Targeted archive + admin usage privacy + cookie/bearer CSRF tests: 28 passed, 140 existing warnings, exit0.
- Separate isolated PostgreSQL lifecycle execution: 1 passed, 38 warnings, exit0. It created/dropped a new admin_archive_<uuid> database on the local mobileparity PostgreSQL only. Validated additive migration twice, filters, retained users/usage, revoked tokens, restore inactive, late active bot fail-visible in all four views + legacy, unsettled-order refusal/rollback, late archived verification refusal and normal pending verification activation.
- git diff --check: clean.

No production calls or account changes; no repository edits by Security. Independent PostgreSQL result log: /tmp/admin-archive-security-postgres.log. No secrets or ordinary user data emitted.

Remaining limits: no browser UI or deployed migration acceptance, no in-flight trading cancellation/serialization guarantee, no final immutable commit identity yet.

Observed at UTC: 2026-12-24T14:18:13.651585+00:00
Tracked dirty diff SHA256: 295a692f5a70c6f706bc41b3d8751b19183ec7c6d9b59a759a808ad407ed1a82
