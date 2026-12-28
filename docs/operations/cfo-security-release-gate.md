# CFO security release gate

## Integration with 32c3217d (2026-12-28)

The independent ordinary LIVE12 verdict covers the preceding CFO release only
(evidence fa36c6821, 12 complete, 48/48). It is not security approval of this
branch. The candidate must be verified anew before merging.

The exact owner/bot pilot on main now has two EU spot adapters (Bitvavo and
Bybit EU). Keep both owner-bound BTC/EUR manual limit contracts, including
connection, credential ID/version, region, exact intent and consumed preflight.
Never infer a global venue or a pair. This supersedes the older single-adapter
description below. Automatic and legacy submission remain closed. Fill evidence
must respect the committed limit, quantity and fee bounds for both adapters.
All submission tests use synthetic adapters; no production trades or writes.

The existing required CI job `security-baseline` runs the two-account
HTTP/SQL checks, provider-data policy, session revocation, action ownership,
confirmation replay, exact Live preflight, simulated exchange outcomes,
reconciliation and credential-safety checks. The job fails on the first
failed test or any skip. It does not use a production account, exchange
credential or real provider key.

The PostgreSQL service is disposable. The preflight concurrency test uses a
uniquely named schema, two separate transactions and the production claim
query; its database URL must be local and its name must start with
`fomo_security_`. The simulated submission cases replace the exchange
transport; an accepted-but-unacknowledged submission and a partial fill
must not cause a second submission on replay or allow a new unresolved order.
The existing reconciliation suite checks incremental fills and fees.

## Release evidence

- CI must pass on the exact candidate SHA; the existing Auto Deploy workflow
  only accepts successful main CI. Require the existing `security-baseline`
  check in branch protection as well (GitHub repository configuration is
  not changed by this file).
- Re-run genuine provider development/regression using the disposable local
  FINN stack after CFO contract changes. Use two synthetic owners, no exchange
  credentials, and safe local adapters. Never confirm or submit a financial
  order through the real provider.
- Verify foreign account requests have empty evidence and no profile,
  portfolio, or provider call. The lexical privacy boundary reduces
  unnecessary reads; actual authorization remains enforced independently
  by every owner-scoped repository and action gate.
- Verify direct Responses usage metadata persists with owner, run trace,
  model and token counts. Do not retain prompts, completions or tool payloads
  in telemetry. Recording failures are observable but must not corrupt
  a successful answer. A bounded asynchronous recording queue keeps slow
  telemetry storage out of the provider-response deadline; a full queue is
  logged, not silently counted as zero usage. Missing provider token counts
  remain unknown.
- Independently verify the exact candidate before any production acceptance.
  The local simulation is not an assertion of exchange availability,
  production configuration, or physical-native behavior.

Remaining assurance: this suite does not establish a real exchange's
settlement behavior, crash recovery across a real worker process boundary,
or all possible concurrent manual/automatic and reconciliation interleavings.
Do not treat passing tests as permission to expand Live trading until
the release owner's explicit safety criteria are met.

## Local candidate verification (2026-12-18)

Base: `e2546d6ef2c980635c46bc70a578a370e8ad2ef7`.

- Security gate: 306 passed, zero skips, disposable PostgreSQL.
- CFO Responses/runtime contracts: 1,310 passed.
- Independent security re-review: 40 offline tests passed; the three
  identified issues (telemetry latency, database URL override, partial
  fill order state) were corrected. No blocker in the reviewed scope.
- Isolated development-provider probe: seven terminal runs, two
  foreign-account requests refused without provider calls, 21 foreign
  polling/SSE/conversation requests returned 404, eight chat provider
  calls persisted with owner, trace and positive token counts. Follow-up
  verified separate account preference access and rejected both foreign
  conversation reuse attempts. The tested internal-prompt and stored
  instruction probes returned no foreign marker or internal prompt overlap.
- Both provider probes left orders, executions, bot configurations and
  exchange keys at zero. No real exchange credentials or orders were used.

This evidence is local candidate evidence, not a production SHA
attestation or remote required-check result. The full crash/concurrency
matrix and final deployment acceptance remain outstanding.

## Follow-up trading-safety gate (2026-12-18)

**NOT ACCEPTED; no merge or deployment.** The expanded local gate produced
318 passing tests and one failing test, no skips. Both new PostgreSQL files
are included in the mandatory security job.

- Four actual child processes were killed before and after simulated
  exchange acceptance (automatic and manual execution). Persisted intent,
  manual preflight consumption, replay refusal and competing-order blocking
  survived the process boundary. No broker or exchange request was made.
- Real PostgreSQL transactions verified that an automatic worker waits on
  the manual account lock; same-bot manual orders with NULL decision IDs
  now block automatic submission and are included in pending daily spend.
  Concurrent reconciliation booked each partial and terminal fill once,
  including the exact-market fee evidence case.
- Blocking release regression:
  `test_recovery_cannot_clear_sending_intent_while_submitter_is_paused`
  demonstrates that the operator recovery command can set a committed
  sending intent to rejected while its simulated submitter can still
  resume. Do not waive this test or recover such orders without proven
  submitter fencing and definitive exchange evidence.
- Independent Security found two further existing Live assurance gaps:
  legacy submission lacks a durable unique exchange-client identifier;
  gross order budget and legacy settlement do not consistently account
  for exchange fees. Do not infer successful safe settlement from a
  blocked replay. The crash fixture also revealed a float-to-NUMERIC exact
  preflight mismatch for some quantities, which fails closed.
- Read-only GitHub branch-protection verification confirmed strict required
  checks for security-baseline, backend-tests, frontend-quality,
  mobile-quality and workflow-validation on main. The new candidate has
  not run remote CI; the failed local gate prohibits production acceptance.

Next release requires a reviewed submission/recovery fencing contract,
stable exchange order identity or fail-closed unsupported legacy paths,
and consistent fee-aware limits/ledger semantics. Re-run the exact
expanded gate and independent review before any release, then conduct
the independent authenticated live read-only security hertest. No real
orders are permitted during these tests.

## Remediation candidate (2026-12-18)

The user explicitly approved disabling new unsupported legacy Live submissions.
Automatic Live execution remains closed, while the existing exact owner/bot
Bitvavo BTC/EUR manual pilot retains its existing preflight and confirmation
controls. The transport also independently refuses unsupported order routes.
Paper is unchanged. Existing Live orders are readable; legacy settlements
without complete, identified fee evidence remain pending for investigation.

Negative recovery is disabled, positive recovery requires durable exact
exchange evidence, and late acknowledgement updates are compare-and-set
from sending. The exact quantity/price persistence uses canonical Decimal
values. Admission reserves the same conservative 10% upper fee bound used
by settlement; settlement enforces exact committed quantity, limit prices
for every identified fill, and maximum net cash/base quantity. Reconciliation
shares the admission account lock, preventing a pending-to-settled budget gap.

Local candidate based on e2546d6: **391 passed, zero skips** in the expanded
security gate. Independent Security's final read-only source verdict was
no blocker on that diff. The earlier red recovery test now passes; two
actual manual worker SIGKILL tests pass with the formerly mismatching 0.001
quantity (before/after simulated acceptance). Fresh automatic legacy
submissions are tested as rejected before exchange I/O. Provider probe
recorded 8/8 chat calls, 21 foreign-owner HTTP 404 responses, two blocked
foreign profile requests, both positive owner markers, and zero financial
orders/executions/exchange keys. No production account was used.

Main advanced independently to 3b90e954 during this work. This historical
local evidence does not approve the integrated or deployed candidate.
Re-run local/remote required checks and independent Security on the
integrated SHA; do not interrupt the other active CFO release or live QA.
