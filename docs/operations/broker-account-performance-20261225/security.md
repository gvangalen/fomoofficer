# Broker account performance — independent Security closure on 6ae

Verdict: **NO_BLOCKER_SOURCE** within the bounded feature and local validation scope below. This closes the independently reproduced desktop transport failure on the successor; it does not change or overwrite the rejected frozen332 verdict, and is not production/provider or overall release acceptance.

## Baseline and scope

Reviewed exact immutable source `6ae320cdcb2953970b6fe9ae4812481cbb550bd5` in `/Users/gvangalen/.codex/worktrees/broker-account-pnl-reviewed/fomoofficer`, including the retained security boundaries from332 and the complete332-to6ae runtime/test delta. HEAD remained exact6ae after validation. Mobile has no source diff from332. Tracked tree remained clean; the existing untracked frontend node_modules symlink was not modified by Security.

The new flow is an authenticated owner-bound broker spot-account performance read/sync and cache, not a FINN action or trading execution path. No execution/cancel/withdraw/transfer API or bot ledger writes were added in this path. The earlier rejection report `/tmp/broker-account-pnl-security-final-332.md` remains retained with its original hash `9963f68697bae5210801a4c99838a29932e84ed258548d9f288e6ff6034ccf57`.

## Checks actually performed

- Independently inspected the precise successor delta. The actual desktop component now calls the shared `readBrokerAccountResult` helper, which consumes already-parsed fetchAuth JSON directly, checks retirement after GET before any sync POST, and checks retirement again before returning the POST result. Abort signals remain forwarded.
- Independently ran `node --test tests/broker-account-performance.test.mjs`: **4 passed, 0 failed**. This includes executing the real component poll path with deterministic hooks, real transpiled fetchAuthInternal and fake JSON200 network responses: the €200 result is displayed, GET→POST preserves credentials/CSRF/no-store behavior, and a retired selection cannot start POST. This is component/transport validation, not browser or device acceptance.
- Pure backend feature suite: **56 passed, 21 warnings**, log `/tmp/broker-account-pnl-security-6ae-pure.log`.
- Combined pure and actual PostgreSQL feature suites on the explicitly authorized isolated review container `127.0.0.1:55438/brokerpnl_test`: **68 passed, 25 warnings, exit0**, log `/tmp/broker-account-pnl-security-6ae-tests.log`. Each PG test used its own UUID schema. No port55437 probe or concurrent Build database use occurred.
- The PG suite exercises durable owner-bound results, actual two-session same-row rotation with an already-stale ORM object, cached-return credential-epoch recheck, independent sync serialization without holding the Live-order lock during RPC, durable pagination resume, null/unknown privacy behavior, staking evidence, authenticated-owner ASGI overrides/no-store headers, and recovery beyond a stale-source rejected baseline.

## Critical and high-risk findings

No unresolved critical or high-risk Security finding identified in this bounded source review. The previous confirmed desktop P1 is closed in the actual consumer path and regression coverage. The opening-boundary cursor now advances at least to the rejected captured_at as well as event+guard, so recovery cannot select that same rejected capture again; pure and real-PG stale-source recovery regressions pass.

Retained controls remain present: immutable raw-SQL credential snapshots and lifecycle-locked current-epoch recheck before publication or cached return; owner/connection/fingerprint cache binding; owner-only shared-rate-limited POST and authenticated GET; private no-store responses; generic allowlisted provider errors; bounded JSON/pages/transaction/time budgets; read-only provider method whitelist; explicit spot-account scope and unsupported staking/subaccount/transfer uncertainty; unknown flow totals remain null; result is verified opening-to-closing cashflow-adjusted equity rather than fabricated lifetime opening zero; historical results retain dated/stale disclosure.

## Verification gaps and recommended next action

All provider traffic in these tests is fake data/credentials. Security made no production request, used no real broker keys, changed no real account, and executed no trade. ASGI authentication overrides do not replace deployed login/CSRF testing. Native/tablet/browser layout and real broker completeness or exchange availability were not independently accepted here. Full backend, independent QA and required CI/deployment gates remain their owners' responsibility.

Proceed to independent QA and the authorized release gates on this exact source, retaining all prior failed evidence and scope limits. The Security PG run is terminal; port55438 review slot was explicitly released to QA with no Security process left running.

Observed UTC: 2026-12-25T09:28:32.418329+00:00
