# Permanent test-account deletion — independent Security closure review

Verdict: NO_BLOCKER_SOURCE for the explicit bounded inactive reserved-test-account deletion scope on the file hashes below. This supersedes /tmp/admin-delete-security-final.md; the earlier review missed the audit INSERT side-effect boundary and must not be used as final clearance.

New closure reviewed:
- `_triggers({system_logs}, insert=True)` runs before data mutations and rejects enabled custom INSERT triggers as well as non-_RETURN rewrite rules on the actor audit table. The new PostgreSQL regression proves that an audit INSERT trigger which would change user2 instead causes transaction refusal with user2 and target retained.
- Dispatch eligibility now accepts actual terminal statuses completed/terminal_failure only with completed_at present and lease_expires_at NULL. Active lease and incomplete terminal metadata remain refusals.
- Previous RLS, cross-owner CASCADE/SETNULL, composite-reference, empty statement-trigger and retained-cost guards remain in place.

Independent executions on the latest source:
- Isolated PostgreSQL adversarial suite: 25 passed, 224 existing warnings, exit0; /tmp/admin-delete-security-postgres-v2.log. A new admin_delete_<uuid> database was created/dropped only on local mobileparity PostgreSQL55434. Includes physical chat/Paper deletion, actor/cost retention, Live/credential/activework protections, cross-owner/RLS/rule/statement-trigger and audit-INSERT refusals, supported composite data, terminal_failure positive path, lease negative paths and late foreign FK insertion serialization.
- Targeted delete, admin usage privacy and cookie/bearer CSRF slice: 28 passed, 140 existing warnings, exit0.
- git diff --check clean.

Source assessment remains bounded: admin-only destructive endpoint with strict typed acknowledgement and email confirmation; self/admin/protected owner guards; ownership graph fail-closed and bounded; no ordinary-account or bulk purge service. No repository edits, production requests or account changes performed by Security. Unknown dependencies must continue returning409 with rollback. No immutable final candidate, browser or deployment acceptance claimed.

Observed UTC: 2026-12-24T14:42:22.942911+00:00

Reviewed file SHA256:
```json
{
  "backend/fomoofficer-backend/backend/services/admin_user_delete_service.py": "1515b58f2c6aed8beed36515281612ee803ef3aee152a8355a9547e907b961de",
  "backend/fomoofficer-backend/backend/api/admin_api.py": "68d01f7e1570040575c0da03e1791c7b987d7e1699b477cfeb8321eaa43d8709",
  "backend/fomoofficer-backend/backend/schemas/admin_schema.py": "b8a6d8b5905dab307bfc3eb7eaf0d97a885d6c0edbae500389af2d152ad78aea",
  "backend/fomoofficer-backend/backend/tests/test_admin_user_delete_postgres.py": "dabb581df745bfb846dcf3af7297d535a3f87e17180387dedb083fd61c73f32e",
  "backend/fomoofficer-backend/backend/tests/test_admin_user_delete.py": "faf9d501510b5b271f1d4f72463f52006d895bfb30cb0c5862f34cc9c0e61709"
}
```
