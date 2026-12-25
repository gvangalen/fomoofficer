# Live owner-denial QA — 2026-12-25

- Exact target: `818cb9f80469eb30a154edb84b8f932a85494786`. Independent public preflight observed backend health HTTP 200/status ok/environment production and frontend build-info HTTP 200; both reported this SHA.
- Existing authorized ordinary USER session, freshly loaded frontend tab. The selected own AAPL 4H Paper bot and linked strategy were visible. A new empty CFO conversation was prepared without changing owner or session.
- One consent click at `2026-12-25T10:18:56.681Z`. The visible diagnostic panel showed `PRIVÉMETING IS NIET BESCHIKBAAR` and fixed code `OWNER_TEST_DOMAIN_UNAVAILABLE`.
- **Terminal verdict: BLOCKED / UI3 UNTESTED.** Questions 0/3, no successful lease observed, no encrypted export, answer, feedback, order, bot, plan or settings action, and no retry.
- Source interpretation of the fixed code: the denied-only same-owner SID read classified the persisted account email as failing the reserved test-domain predicate after its session and account checks. This is a fixed classification, not a plaintext value. An earlier ordinary profile and `/api/auth/me` read in the same browser session displayed a reserved `.example` domain. The difference is not reconciled by available UI evidence; do not infer a specific database, claim or deployment defect from it.
- Earlier live `OWNER_NOT_ELIGIBLE` and other blocked attempts remain separate. This measurement makes no claim about model question understanding, data selection, answer quality or publication.
