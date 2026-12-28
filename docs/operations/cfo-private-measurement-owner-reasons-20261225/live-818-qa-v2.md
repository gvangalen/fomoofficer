# Live owner-denial QA — corrected domain classification

- Exact target: `818cb9f80469eb30a154edb84b8f932a85494786`. Independent public preflight observed backend health HTTP 200/status ok/environment production and frontend build-info HTTP 200; both reported this SHA.
- Existing authorized ordinary USER session, freshly loaded frontend tab. The selected own AAPL 4H Paper bot and linked strategy were visible. A new empty CFO conversation was prepared without changing owner or session.
- One consent click at `2026-12-25T10:18:56.681Z`. The visible diagnostic panel showed `PRIVÉMETING IS NIET BESCHIKBAAR` and fixed code `OWNER_TEST_DOMAIN_UNAVAILABLE`.
- **Terminal verdict: BLOCKED / UI3 UNTESTED.** Questions 0/3, no successful lease observed, no encrypted export, answer, feedback, order, bot, plan or settings action, and no retry.
- Corrected same-owner UI classification from an earlier ordinary account view: **B**, a reserved `example.com` documentation domain, not a `.example`, `.invalid` or `.test` top-level domain. The source `TEST_ADDRESS` predicate accepts only the latter forms. The fixed consent category and the visible address classification therefore align: the account is outside the measurement's explicit test-domain allowlist. Exact email, owner ID and raw database bytes remain private/unread. No database representation or normalization behavior is inferred.
- Earlier live `OWNER_NOT_ELIGIBLE` and other blocked attempts remain separate. This measurement makes no claim about model question understanding, data selection, answer quality or publication. No owner substitution or eligibility change is authorized by this report.

This v2 report supersedes the earlier imprecise `.example` wording in `/tmp/cfo-private-measurement-owner-reasons-live-818-qa.md`; the original artifact and hash remain retained as history.
