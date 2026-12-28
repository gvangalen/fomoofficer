# Broker account performance — frozen332 independent Security review

Verdict: NOT_CLEARED_SOURCE for the complete candidate. The desktop consumer has a confirmed functional P1; do not treat green backend tests or this review as full release approval. Source target332b6c716335e22a8038b57c7cd5764a4f5f25e2 remained unchanged during the checks.

## Blocking finding

Desktop `components/portfolio/BrokerAccountResult.jsx` awaits fetchAuth and then calls response.json() on GET and POST results. Actual `lib/api/auth.ts` already parses application/json and returns the object. Thus each successful JSON response throws TypeError and is presented as history_unavailable. Independently reproduced with the real transpiled fetchAuthInternal and a local fake200JSON response: returned status ready, jsonMethodType undefined, subsequent .json() TypeError. Fix the actual component poll path and cover the real parsed-return contract, including retirement before POST. No production request used.

Root also retained an independently reported Architecture opening-cursor defect for a successor; it is not waived by this Security report and was not independently scored here.

## Security boundaries verified

- Fresh raw-column immutable KeySnapshot replaces stale ORM credential rechecks. Initial, final and cached-return paths bind the current singleton owner/connection/fingerprint; lifecycle lock does not cover provider RPC.
- Direct authenticated owner paths; private no-store HTTP cache headers; shared owner/IP POST admission; no client-supplied owner authority. Cache migration has owner FK and bounded object JSON; reads bind owner, connection and fingerprint. Public DTO excludes credentials/raw provider errors and returns opaque account_binding.
- Bounded read-only history/staking/balance calls, fixed snapshot source guard windows and a verified opening period instead of fabricated opening0. Known uncertainty yields null P&L, and unknown funding/fees no longer become zero totals. Fixed-staking/subaccount/unsupported transfer types fail closed for spot-account scope.
- Manual and bot trades remain provider facts, not duplicated ledger writes. No execution/cancel/withdraw/transfer function or FINN tool/schema delta observed in the new path. Balance-change reset is owner/connection/fingerprint/end-bound; cached historical values are dated, not a current-return claim.

## Independently executed tests

`BROKER_PERFORMANCE_TEST_DATABASE_URL` pointed only to the explicitly disposable local brokerpnl_test database on port55437. Each test created/dropped its own UUID schema. Combined pure and actual PostgreSQL suites: **67passed,25warnings,exit0**, log `/tmp/broker-account-pnl-security-332-tests.log`.

Includes owner isolation, actual two-session same-row rotation while an ORM object stays stale, cached-return rotation, provider-error privacy, fixed-staking absence, separate sync serialization while Live-order lock remains free during RPC, durable page resume, opening capture/recovery, state reset, authenticated-owner ASGI overrides and no-store response headers. These use fake provider data/credentials; they are not real broker or production acceptance. ASGI owner overrides do not replace full deployed authentication/CSRF testing.

No repository edits, production requests, real keys, protected fixtures or ordinary user account changes performed by Security. Dedicated PostgreSQL check is terminal and released for other local QA. New successor needs focused review/regression gates; frozen332 failure remains retained.

Observed UTC: 2026-12-25T09:21:16.385222+00:00
