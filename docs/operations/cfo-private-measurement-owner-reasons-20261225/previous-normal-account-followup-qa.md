# Read-only owner follow-up — 2026-12-25

Same existing ordinary authenticated test account; no account or session switch, logout, consent, question, fixture access or write.

- Current account role `user`: **yes**, confirmed by normal `/api/auth/me` browser navigation and visible profile UI.
- `is_active=true`: **yes**, confirmed by normal `/api/auth/me` browser navigation.
- Displayed email belongs to a reserved `.example` test domain: **yes**, confirmed by visible profile UI.
- Normal reauthentication of this same account without requesting credentials from the user or Root: **unknown** from current evidence. It was not attempted.

The successful ordinary account endpoint confirms current ordinary authentication. Code requirements concerning verified SID remain source-contract facts; no hidden SID field was inspected or asserted. The earlier `OWNER_NOT_ELIGIBLE` consent result remains unresolved and no exclusion/cohort property is inferred.
