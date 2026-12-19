# Mobile parity: real backend validation

This is local integration evidence, not a production or store release. The
mobile candidate is isolated from the coordinated FINN production release.

## Implemented gaps

- Bots now exposes the existing direct Paper price → preview → explicit order
  confirmation API and the Live exact-market preflight workflow. Server
  execution gates remain authoritative, including `EXACT_MARKET_EXECUTION_PENDING`.
- Preview shows server price, quantity, fees, source time, cash projection,
  confirmed cash target, alert floor and backend warnings. Setup/indicator
  warnings require explicit acknowledgement and a new preview.
- Order intent is stored before sending in native Expo SecureStore; development
  memory fallback is not used. Web requires durable storage and Web Locks.
  Owner/bot locks serialize simultaneous inline/sheet controllers. Unknown,
  sent and partially filled orders retain their reference across remounts;
  another order is blocked until an owner-bound terminal status is verified.
- `GET /api/orders/manual/status` reads the existing authenticated-owner order
  by idempotency key and checks bot identity. It makes no broker request or
  business write. Absence of a row remains unresolved, never proof of rejection.
- Bots includes explicit Paper reassessment, read-only Live assessment and the
  existing three-scenario backtest. Portfolio/configuration/decision/trade
  resources refresh after a server result.
- Broker settings supports Bitvavo and Bybit, optional passphrase and the server's
  single-active-exchange rule. Inputs are cleared after use and on switching.
- Expo now actually inlines `EXPO_PUBLIC_API_BASE_URL`; optional environment
  access previously silently ignored the selected test backend.

FINN chat's manual-order, Live activation and rebalance restrictions are not
lifted. Desktop uses the same server restrictions. No separate one-click
rebalance execution endpoint exists to port.

## Environment and data

FastAPI and Celery use the real product entrypoints against an isolated Docker
PostgreSQL database and Redis (project `mobileparity`, loopback API 18001,
PostgreSQL 55434 and Redis 56381). Current schema and migrations were applied.
No protected production QA fixture, production credentials or exchange keys
were used. Two disposable ordinary accounts use real password hashing/login,
sessions and independent ownership. Their credentials remain outside Git.

The optional guarded `ops/local-finn/finn-local.sh reports-schema` bootstrap
completes historical report tables which predate the normal migration baseline.
It is local-only, checked against the engine's actual host/database/user, and
has 5 refusal/acceptance tests. A real desktop print server points to the same
API for PDF checks.

Market verification used a public BTC/EUR provider quote with its provider
observation time, imported into this local database. Plans, bots and virtual
capital are controlled test fixtures. API responses and writes are real, not
intercepted mock JSON. This does not establish a connected broker's execution,
all market providers, or current production account balances.

## Build and regression evidence

Application order/security source: `df088d78ac5a86f77761aa7643a5c29d31d64612`.
The following `5d54615aa` changes only a duplicated localized new-bot prefix.

- Mobile TypeScript and 111 tests passed; Expo lint has 0 errors / 80 warnings.
- Web, iOS and Android Expo bundles exported. The real-backend web bundle was
  checked for the literal configured loopback host before browser acceptance.
- Signed generic iOS Release build and strict codesign verification passed.
- New status-route and existing order/key/preflight tests: 28 passed, 1 skipped.
- Canonical root backend suite: 8246 passed, 10 skipped. An earlier run from the
  backend directory with a local queue prefix failed 14 environment/path
  expectations; rerunning from the root with the normal queue policy passed.
- Local report-bootstrap guards, new status route and canonical local integration:
  12 tests passed. This later helper adds no production schema migration.
- Frontend focused suites: i18n 61, commands 152, proposals 13, PDF 2 and setups
  22 passed. The stale literal report-heading assertion now verifies the shared
  desktop header and Fomo Officer/CFO branding in all three supported languages.
- Independent Security and Architecture found no scoped blocker on `df088d78a`;
  both also accepted the later opt-in local report bootstrap.

## Independent real-backend results

The original [matrix](qa/real-backend-2026-12-19.md), subsequent
[fault/additional-test report](qa/real-backend-addendum-2026-12-19.md) and
[PDF repair acceptance](qa/real-backend-resolution-2026-12-19.md) are retained
separately. Their original SHA256 values are preserved in the later reports.
The failed queued-PDF evidence was not overwritten with a pass.

| Feature | Actually measured |
| --- | --- |
| Login/ownership | Real logins and current-user reads; cross-owner bot/preview denied; ordinary user admin access denied |
| Portfolio | Real virtual cash transfer/replay, Paper buy/sell and matching persisted cash/position |
| Analyse | Exact BTC/EUR workspace/watchlist reads; 220 provider candles on the exact chart route and 34 closed historical candles in the legacy asset-wide store |
| Bots | Mobile Paper preview and explicit fill, buy replay without duplicate, daily DCA guard, reassessment; all three backtest scenario routes return valid results |
| Response loss | A real Paper sell response was aborted after the backend request; pending survived reload and owner-bound `filled` status restored the UI with exactly one trade |
| CFO | Real run returned the same Paper cash and BTC value as the portfolio at that source moment; no official production coaching matrix is implied |
| Reports | Mobile generation/history/status/readback, authenticated valid PDF, plus a newly queued background PDF on final source |
| Admin | All four dashboards at 390/320 px with real authenticated API reads; no admin edits |
| Layout/navigation | Portfolio, Analyse, Plan, Strategies, Bots, CFO, Reports, Profile and admin at 390/320 px |

The queued PDF test exposed a real status deadlock: the PDF task changed the
snapshot to `generating`, while its print route required content `ready`.
The fix commits complete content/token/expiry as ready, keeps PDF progress in
its existing fields, waits for the current hidden print marker, and binds the
snapshot to the saved report identity. Legacy tables without an `id` use the
same stored-date fallback as the existing authenticated export. No public
ready/token/expiry gate was weakened.

On final source `3f195d23c`, a new normal mobile generation produced a correctly
bound snapshot and a 142953-byte background PDF with valid magic; the separate
authenticated PDF export returned 200. Unknown, expired and incomplete snapshot
requests still returned 404/410/425. Security and Architecture accepted this
source; 75 focused report regressions passed, including legacy-ID behavior.
Old failed local jobs were retained in Redis DB0; the final hertest used DB4/5
and separate dedicated report/FINN workers under `mobile-parity-final-`.

Backtests had zero trades because historical scores were absent; the UI
explicitly reports insufficient evidence. These checks do not validate strategy
performance or a backtest with historical scored trades. The legacy historical
store lacks market identity and is not evidence of exact-pair isolation.

## Known acceptance limits

The physical iPhone currently reports `unavailable`; the latest build has not
been installed or accepted on that device. Android native interaction, real
APNs delivery, connected Bitvavo/Bybit key validation and real Live financial
execution are not proven by a signed build or bundle export. No real-money
order was placed. A deliberately unresolved order stays blocked until server
reconciliation; the app never guesses a safe retry from a missing response.

Positive broker imports/fills, Live source balances, native iOS/Android gestures,
real push delivery, real review-image selection and administrator mutations
remain outside this measured local scope. Full desktop/native equivalence must
not be inferred from empty states or from the feature inventory alone. All
runtime changes remain in draft PR #1786; no production deployment occurred.
