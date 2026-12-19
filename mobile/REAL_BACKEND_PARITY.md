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

## Known acceptance limits

The physical iPhone currently reports `unavailable`; the latest build has not
been installed or accepted on that device. Android native interaction, real
APNs delivery, connected Bitvavo/Bybit key validation and real Live financial
execution are not proven by a signed build or bundle export. No real-money
order was placed. A deliberately unresolved order stays blocked until server
reconciliation; the app never guesses a safe retry from a missing response.

The functional API/browser matrix and its remaining coverage limits are recorded
below after independent QA completes. Full desktop/native equivalence must not
be inferred from empty-state checks or from this feature inventory alone.
