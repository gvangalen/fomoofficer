# Independent QA — protected runner SID repair

Source `7477cde3ef4979ee0068edc9540440d6bad3823f` is scoped clear for the auth-only repair. Compared with `6ced60b766819511e2ffe62e9c37d0058f5f86cf`, only `run_finn_production_qa.py` and its owning SID test change. Candidate `81a97860ff8256adf8c45baf6df2f3afd09aa5bf` adds only status/goal documentation.

The profile now enters the existing owner-bound `_qa_read_auth_session` for 20 minutes, covering the 600-second journey and 600-second margin. The old SID-less issuer remains excluded from this profile. Existing owner fixture checks, release/origin/profile flags, protected probe, API auth guard, and cleanup logic are unchanged.

Independent targeted tests: 201 passed, 1 existing skip, provider disabled. A fresh schema-only database in the designated loopback PostgreSQL container and a disposable QA-marked owner produced this real local HTTP sequence: SID-less `/api/auth/me` 401; active owner-bound SID 200; revoked SID reuse 401. The signed SID matched the sole owner-bound session row and its lifetime exceeded 19 minutes. Bot/run/proposal counts stayed zero. No provider or production calls. Witness JSON SHA256 `95b9fd2c75d80446bae1512369fe8670ed3a73eb5f97963549cc726f03adadd3`.

This establishes the repaired authentication lifecycle only. It does not measure a protected child, profile or strategy proposal, execution, or coach output. Production run `52077613228` remains `NOT_STARTED` with preflight HTTP 401; it has not been retried.
