# Multi-broker account contract — isolated local implementation

Status: local implementation; exact backend and client gates passed, independent
source/UI/targeted QA checks clear within their reported scope. No PR, push, main merge, deployment, real key or real order.
Base: cf39360aa7309ff703121e7670feb0c8f907b63a. Earlier checkpoints below are
historical and retain the original findings; they are not current gate claims.

## Current measured local scope (source 0ef4e689a)

- Two distinct EU connections are admitted through ordinary authenticated API
  calls. Each bot pins its owner-selected connection and credential generation;
  the saved binding is preserved in list/editor DTOs and is locked in the UI.
- Real local HTTP → Redis → Celery → PostgreSQL tests use explicit broker client
  doubles with all external network disabled. Bitvavo bot A and Bybit EU bot B
  each submit to their own account, settle one 0.1 BTC fill at EUR100 and EUR0.01
  fee, and create one ledger row. A repeat task creates no second ledger row.
  The existing strict single-owner/single-bot pilot was switched sequentially
  in the local launcher; it was not expanded or bypassed in product code.
- A deliberately mismatched frozen intent returns409 before sending. Actual SQL
  proves no new order, an unconsumed checkpoint and one denied-action audit.
  A correct decimal intent is stored with exact Numeric/Decimal bindings.
  Acknowledgement remains `sent`, not a fill. Duplicate confirms return the same
  order without another provider submission; pending orders block unlinking.
- A simulated remote acceptance followed by timeout leaves an
  `unknown_exchange_state` order and consumed checkpoint, with no execution
  ledger. Duplicate confirmation and read-only recovery lookup cause no resend.
  Recovery reads only the original connection/generation/pair/client identity;
  a foreign owner cannot read the order. The unresolved row is retained in the
  disposable lab rather than erased or claimed settled.
- Two-account holdings total 5.2 BTC and EUR1479.98 cash after those two fills;
  combined equity is EUR1999.98, exactly the initial EUR2000 minus EUR0.02 fees.
  Bot positions are not added a second time. When Bybit is unavailable (after
  the existing30s cache expires), Bitvavo's EUR1199.99 remains known while Bybit
  and combined equity become unknown. Paper has no Live membership.
- Per-account history stays separate. Actual coeval account readings stored by
  the canonical snapshot service produce covered joint history EUR1999.98.
  Older non-coeval hourly points correctly remain incomplete, not a fabricated
  continuous combined return. Bybit cashflow-adjusted performance remains
  unknown. The real-PG coexistence fixture retains a previously verified
  Bitvavo result with a second or unavailable Bybit account.
- Independent desktop and390px UI read/navigation QA accepted310b2edc4:
  both fixed accounts show correctly, disconnect controls have visible and
  accessible labels, Portfolio survives refresh and has no page overflow.
  No UI save/unlink/order action was performed in that independent screen run.
  API/worker execution evidence is the separate actual HTTP lab described above.
- Web typecheck, i18n lint,61 i18n tests,192 command tests,14 proposal tests,
  dependency audit and production build pass; export has no local API URL.
  Mobile typecheck,161 chat/contract tests and Expo web/iOS/Android exports pass.
  Mobile lint:78 warnings, zero errors. Expo exports are not native archives or
  physical-device/provider execution proof.
- Final canonical backend on the unchanged0ef backend tree: **10394 passed,
  48 skipped,2905 warnings,537.34s,exit0**. Log SHA256
  `b10e220a20f6576bd6de05e3eea46f509afba9623f25bc762383eba1b16ccacb`.
  The earlier10371/48 run and deliberately aborted successor runs are retained
  separately; none is substituted for this final result.
- Independent Architecture closed the source boundaries through0ef4e689a.
  Ops now requires full writer quiescence before checkout, applies the identity
  migration after the performance migration, validates the catalog contract,
  and refuses rollback to singleton writers or missing/partial/unknown schema
  probes. PostgreSQL and offline shell-stub tests cover wrong same-name
  FK/CHECK/index/trigger/function definitions, disabled triggers, empty/partial
  schemas and incompatible targets. No PM2, SSH or deployment was executed.

## Remaining production-readiness boundaries

This task stops locally. The manual exact path preserves existing BTC/EUR,
owner/bot pilot, confirmation and risk restrictions. Legacy automatic/semi-auto
Live submission is explicitly blocked until it has the same durable identity
and confirmation lifecycle; this is not general automatic Live support.

Existing unproved Live bots are paused by migration, never silently assigned to
an account. Historical unbound orders remain unresolved and prevent unsafe
replacement/rebinding. The UI does not claim a verified same-account credential
rotation workflow; an unverified replacement is a different connection. Legacy
unbound feed events are retained, not guessed into a newly qualified identity.

Pinned SDK/HTTP-stub tests validate the EU adapter/host/permission/pair/fill
contract, but no real Bybit EU account, instrument, liquidity, rights or sandbox
has been tested. Global or EU website demos are not evidence of an EU V5 API
sandbox. A measured stable server API/worker egress IP and actual read-only EU
account/instrument checks remain required before a real key is attached. No
IP is invented in this repository. Bybit historical imports/derivatives remain
unsupported and fail closed at the global-client factory. No transfer,
withdrawal, conversion or derivative permission is requested.

A safe future release must preserve the identity schema and use forward repair
if an older singleton writer is incompatible; automatic schema downgrade is
not supported. Joint cashflow performance and internal transfer netting are
not asserted without verified per-connection flow coverage. CFO READ DTOs carry
public connection identity only; no coach behavior/content acceptance follows
from these portfolio tests. Login preview and the other CFO worktree are excluded.

## Boundary

Multiple owner connections must not mean a choice of credentials at send time.
A Live bot selects exactly one broker account. Market-data venue and execution
broker/region remain different identities. Paper has no broker connection.
No coach routing, provider, publication or action policy changes are in scope.

## Proposed persisted identity

Introduce broker_accounts with stable owner-bound connection_id; legacy IDs equal
exchange_keys.id to preserve historical snapshot IDs. Existing exchange_keys become
append-only credential generations with account_id and credential_version. Never
overwrite old secret material or reinterpret an old fingerprint. Canonical broker is bitvavo or
bybit; EU Bybit selects the pinned CCXT bybiteu implementation, not global bybit.
No caller-provided URL/hostname is accepted. Existing global Bybit keys are not
silently interpreted as EU keys.

One active connection per owner/broker/region is initially allowed. This supports
Bitvavo and Bybit EU together without treating two API keys for one provider
account as two independent balances. Multiple subaccounts on one broker require
a separately verified provider account identifier and are not inferred from keys.

A Live bot pins connection_id and credential_version. Preflight and persisted
order additionally pin region, canonical broker, key hash, exact pair, quote,
intent and existing context/decision hashes. The same tuple must hold under the
existing lifecycle lock before sending and during recovery/reconciliation.
There is no first-key, other-broker or regional fallback.

## Lifecycle and legacy data

Unverified replacement creates a new account rather than claiming physical-account
continuity. Replacing credentials must fail while any corresponding Live order is ready,
pending, sending, sent or unknown. Legacy unresolved orders with no account
identity block mutation conservatively. A proved same-account rotation creates an append-only version and pauses
bound bots; unproved replacement gets a new connection ID; it never silently rewrites a bot/order identity. Deleted connections
are soft-deactivated and referenced history remains. History-bearing bots cannot
be rebound to a different account. Fresh explicit owner selection is required
for unproved legacy bindings. A migration must not assert historical identity
merely because the owner happens to have one active key today.

## Portfolio

Read each connection independently with existing bounded freshness/valuation
checks. Return an explicit record for unavailable/unsupported connections. A
combined complete EUR equity exists only when every included connection has a
complete, fresh account valuation and there is no duplicate identity. Never sum
bot balances on top of broker accounts. Same asset held at two brokers is valued
once within each account, then summed. Paper never enters Live totals.

Account history and performance retain connection/credential epoch identity.
Combined history requires identical covered time buckets and complete account
membership; changing membership cannot become investment return. Combined
cashflow-adjusted performance requires matching start/end coverage and verified
external flows; internal transfers cancel only when both sides and amounts are
verified. Unknown crypto transfers or missing coverage yield incomplete result,
not zero. Existing Bitvavo performance data and formula remain valid for their
original single-account scope.

## Bybit EU adapter

Pinned CCXT is 4.5.98 and includes bybiteu (hostname bybit.eu, spot default).
Official V5 guidance documents api.bybit.eu for EEA accounts; the EU guide also
warns that product/permission availability is account-specific. EU trading
permissions and instrument support must be verified by read-only provider
responses. Only spot limit orders with exact supported pair, precision/limits,
client order identity and existing EUR risk semantics may advance. Unsupported
quote/market/permission/order status remains blocked. Never enable leverage,
margin, transfer, withdrawal or conversion as part of this adapter.

No production server egress IP has been measured in this local task. Do not
publish an invented or ingress/home IP as the whitelist value. Deployment
readiness requires an Ops-owned measured, stable outgoing API/worker IP proof.
No real key is required or permitted in local tests.

## Acceptance work remaining

Two synthetic owners, two brokers and identical assets with different balances;
complete aggregation without double bot equity; one failed/stale source; Paper
separation; original Bitvavo regressions. UI → authenticated API → worker →
persisted test order for bot A on Bitvavo and B on Bybit EU. Wrong owner/account,
rotated/deactivated key, wrong pair/quote, duplicate submit, unknown execution
and reconciliation must remain isolated/fail closed. Test migration and key
lifecycle under real local PostgreSQL transactions. Independent QA/Security
review final exact source. No main merge, publication or real order in this task.

## Verified external references

- https://bybit-exchange.github.io/docs/v5/guide (EEA hostname and account caveat)
- https://www.bybit.eu/en-EU/learn/bybit-guide/what-is-api-trading-and-how-to-set-it-up-on-bybit-eu
- https://bybit-exchange.github.io/docs/v5/order/create-order
- https://bybit-exchange.github.io/docs/v5/user/apikey-info

## Local progress checkpoint (not a candidate)

- Additive identity/schema foundation: f512 initially SOURCE_BLOCKED for revoked
  generations and SQL NULL environment. Successor 929 closes both; independent
  Architecture/Security NO_BLOCKER_SOURCE for that phase only. Nineteen local
  identity/real-PostgreSQL tests pass. Historical rejection is retained.
- Pure complete-coverage equity aggregation: eight synthetic tests pass. A missing
  or stale member makes the combined amount unknown. No bot equity is an input.
- Pinned CCXT EU spot HTTP-stub contract: ten tests pass, actual SDK records only
  EU host, spot category, no leverage and stable orderLinkId. This is not a real
  EU instrument/liquidity/permission or order acceptance claim.
- Subsequent execution/read/lifecycle wiring is WIP. Public connection creation
  still refuses a second account. No Ops migration registration, production
  change, real key, real order or source publication occurred.
- Initial unchanged legacy bot/recovery/repository suite: 129 pass / 29 fail on
  the new mandatory account contract. This is NOT a passed gate. Fixture/schema
  migrations and genuine regressions must be separated and closed without
  deleting negative assertions before any local candidate can be proposed.
- Legacy automatic Live execution lacks the durable exact preflight contract;
  it is now explicitly blocked. The confirmed manual exact path retains the
  existing owner/bot pilot allowlist and BTC/EUR restriction. Automatic Live
  operation is not claimed supported by this WIP.
- Own disposable PostgreSQL: loopback 55439 only. Docker's custom subnet pool was
  exhausted; a dedicated container on the existing default bridge provides the
  isolated lab. Other agents' databases, Redis and APIs were not modified.

## Data/transport checkpoint after 64eb (local only)

129 targeted identity, real PostgreSQL, API, EU transport, projection, history,
performance and risk-context tests pass. The independent 64eb QA rejection is
retained: selected-account pending exposure and aggregate float overflow now
have fixes and regression cases, awaiting independent successor review.

Performance cache identity is per owner/account/fingerprint. A real PostgreSQL
coexistence fixture preserves a previously verified Bitvavo result when a second
EU account is added or unavailable. Bybit performance remains unknown without
its own verified cashflow coverage; no account result is reassigned.

EU transport checks final HTTPS destination, rejects redirects/proxies and
restricts signed operations to bounded spot reads and persisted spot limit
orders. These are mocked pinned-SDK tests, not EU provider/sandbox validation.
The full feature is unfinished: two-account creation remains gated, UI/worker
acceptance and the initial legacy regression failures remain open. No release.

## UI and settlement source checkpoint (unfinished, local only)

Independent d31 review was blocked on epoch fingerprint mismatch, loss of known
cash when free cash was absent, and unresolved legacy membership admission.
Backend successor24f39cfee closes those findings in scope; QA supplied an actual
PostgreSQL v2/coexistence regression which fails on d31 and passes on24.
All historical findings and test logs remain preserved separately.

The current successor introduces explicit account selection in web/native bot
settings and per-account Portfolio/result/history views, with owner/selection
retirement. The completed fast-display branch d6c792 was merged locally; login
preview remains separate. Live previews expose the selected public binding and
selected-account cash consequences. Paper clears a binding explicitly.

Second-account admission now allows only two distinct supported EU providers
under the lifecycle lock; unresolved legacy membership still blocks admission.
This removes the development singleton gate only in this isolated source, not
in production. API/worker/UI acceptance is still required.

EU settlement requires explicit V5 execution IDs, order/market/side/quantity,
feeCoin and cumulative fee coverage. Missing facts remain unresolved; acceptance
is not a fill. Seventeen pinned-SDK synthetic fee/reconciliation cases pass,
alongside unchanged Bitvavo settlement tests (81 targeted tests total). The old
automatic worker submission entry is closed; confirmed exact manual flow is the
only supported Live send path. No ordinary automatic Live support is claimed.

Web build/typecheck/i18n and192 command tests, mobile typecheck and161 tests
pass in this stage. Mobile lint reports78 warnings and zero errors. These do not
resolve the original29 legacy fixture/contract failures or constitute whole
feature acceptance. Full backend diagnostic and fixture migrations are underway.
No real provider, sandbox, server egress IP, real key/order, PR, push or release.
