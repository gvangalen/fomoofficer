# Independent broker account P&L QA — source332

Verdict: **SOURCE_BLOCKED P1**, exact332b6c716335e22a8038b57c7cd5764a4f5f25e2. Do not promote this pin. Previous unrelated PR1810/root diagnostic release remains separate.

## Finding

**P1 — Desktop result polling misuses the established parsed-JSON transport contract.** `frontend/fomoofficer-web/components/portfolio/BrokerAccountResult.jsx:24,28` calls `.json()` on the value returned by `fetchAuth`. `lib/api/auth.ts:294–300` already parses application/json and returns the payload object. On a normal successful account-performance response, response.json is therefore not a function; the catch sets error state and hides every valid result. It also prevents the sync branch from being reached on an ordinary parsed GET. Security reported this while review ran; QA independently inspected both caller and transport implementation and confirms the mismatch. Existing two client model tests per platform validate only canShowBrokerResult and could not catch it. Closure needs a real polling-path test using the established parsed-object shape, not a Response double; also retain retirement/abort-before-POST checks.

Build separately reports an Architecture opening-cursor P2 and is preparing a coherent successor; that reported finding is not independently waived by this review. No source on332 was changed, and no new candidate is implicitly accepted by this report.

## Independent tests on exact332

- Backend pure suite: **55 passed**,21 existing deprecation warnings,0.79s.
- Opt-in isolated actual PostgreSQL suite: **12 passed**,25 warnings,2.66s, after explicit Security terminal/port55437 release. URL constrained to local brokerpnl_test; each test owns/drops its random schema. Command used the existing isolated validation venv and BROKER_PERFORMANCE_TEST_DATABASE_URL, with all provider behavior mocked. Log /tmp/broker-account-pnl-qa-pg-332.log. No production/live broker connection.
- Web client result-model tests: **2/2 passed**.
- Native client result-model tests: **2/2 passed**.

Combined targeted backend67/67 is useful arithmetic/persistence evidence but does not override the desktop integration blocker. No tests added or changed by QA.

## Source review coverage

Reviewed service Decimal P&L closing-opening-deposits+withdrawals, manual/bot fills included through account equity without double-subtracting trading fees, explicit dated first verified opening/frozen closing (no all-time zero invention). Missing/nonfinite/unsupported movements and ambiguous crypto transfers/transfer fees, duplicate IDs, unstable page totals, boundary overlap and incomplete staking/balance evidence do not publish partial result. Reviewed five-page bounded resume and transaction cap, fresh owner/key fingerprint projection, cache scope, short lifecycle recheck/commit after broker RPC, separate sync serialization, invalidation/error/private-response handling. PG tests cover owner scope, same-row key rotation, frozen GET/POST parity, six-page durability, opening creation/recovery and no lifecycle lock around mocked RPC.

Reviewed owner-token/focus/abort cleanup on client source, date/opening/closing/flow/fee display, finite/account-binding/arithmetic display gates, info affordance, Live-only integration and Paper result preservation. Client polling integration is rejected as above; no browser/device flows tested. Migration is separate per-owner cache with user cascade, deploy runner includes it; existing execution/FINN/bot-ledger services are not changed. Export regeneration exists but was not independently artifact-parity accepted because source is blocked.

## Boundaries

Read-only QA except explicitly authorized local disposable PG test fixtures and schema cleanup. No production/provider/auth/real owner/holdout/GUI/account operation, mainmerge/deploy or product/test edit. Dependencies links were already present and left unchanged. Build full backend and canonical mobile/web gate reports remain Build-owned evidence. Build8 installed phone predates this feature. No financial-product or broad CFO/live acceptance inferred.

## Reviewed source SHA256

- `backend/fomoofficer-backend/backend/api/bot_api.py`: `83bec26a6ad5eb1eb45c1e22868f25f4984ea7dc5b658d0df5bb81947f6abecf`
- `backend/fomoofficer-backend/backend/scripts/migrations/2026_12_25_broker_account_performance.py`: `b2e49043f2eca3dcc348085affe59bcf54d17a28577ea12dd2672aafc409f321`
- `backend/fomoofficer-backend/backend/services/broker_account_performance_service.py`: `4ee24bcbc6589a2a868e41b8ccaf5189313ed992736de9a8ed5357f7cfe5df12`
- `backend/fomoofficer-backend/backend/tests/test_broker_account_performance.py`: `6c44beb6c861a203f55759994968fd865f4fb22256b2fbe407665844834c1ae9`
- `backend/fomoofficer-backend/backend/tests/test_broker_account_performance_postgres.py`: `41feb377f9dcfac32916cb8321f15b722b97d09ae4408da6e2e6a219145232dc`
- `frontend/fomoofficer-web/app/(protected)/portfolio/page.jsx`: `135cb87d036c3d077345f03cc7b7d59579249a987ed464c07c3147e7ae242302`
- `frontend/fomoofficer-web/components/portfolio/BrokerAccountResult.jsx`: `cac8332ca6a5b050f1dd70be7c28be465ecb718760644951f3d762efdab787cd`
- `frontend/fomoofficer-web/lib/brokerAccountPerformance.mjs`: `e499fa010c7dd955c96a3b6c4233d46794022668e6265d29ea8e1d64e77681ea`
- `frontend/fomoofficer-web/lib/brokerAccountPerformanceCopy.json`: `d884e06a05c645bc4e08e38aaeda614f9ef372497878d59a14b1ea916ed89bbb`
- `frontend/fomoofficer-web/package.json`: `9467aaf49bba521fe336d4983625a65546a1a480c3ef08926a8c5b5c909492c5`
- `frontend/fomoofficer-web/tests/broker-account-performance.test.mjs`: `00d307137dc2bebb282fef41a12a568fe1360ebc186f0bc6610d98723b2717fd`
- `mobile/scripts/broker-account-performance.test.mjs`: `4cded2e7f4990341439da79ce8941893c45fcdee9bb379f972b22d325c79668a`
- `mobile/src/components/portfolio/BrokerAccountResult.tsx`: `eaf24083feb90b20e37bc8922d53ead67b34e06f359342414b4415eaa6abb035`
- `mobile/src/screens/PortfolioScreen.tsx`: `d93c96a22b3e85421eb7e13c2fb39c89f132547a17a63a9ca453580b055fa0e8`
- `mobile/src/services/brokerAccountPerformanceCopy.json`: `d884e06a05c645bc4e08e38aaeda614f9ef372497878d59a14b1ea916ed89bbb`
- `mobile/src/services/brokerAccountPerformanceModel.ts`: `bf1657c584ab4a6acf51d63300e22f6854d409f877c290af6610051c5bcbc9b4`
- `ops/deploy/deploy_env.sh`: `be2eb9c81cb3002200024ec97321afa410036c2793fbf2e349fb73edb18d8da1`
