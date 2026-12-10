# Fomo Officer iOS App Store release

Status: candidate work in progress. This document does not declare App Store readiness.

## First-release scope

The product owner confirmed that the iPhone app must support **both Paper and Live** trading. A Paper-only submission is not the intended release. The native app and backend must therefore be accepted separately for each environment, including bot configuration, explicit risk acknowledgement, exchange connection, portfolio attribution, order preflight, order confirmation, reconciliation, and account deletion with open exposure. No real Live order may be used merely to pass App Store QA.

Current gap: mobile shows both portfolio environments and can edit bot configuration, but it does not yet expose the full Live order preflight/confirmation path. The CFO `manual_order` and `activate_live_bot` proposal operations are blocked by the backend execution gate. The guarded bot order API also returns `EXACT_MARKET_EXECUTION_PENDING` for a Live bot bound to a `market_id`. This is an intentional fail-closed product boundary, not a mobile display bug. Exact-pair routing, exchange-side order identity, broker reconciliation and safety validation must be completed before a native Live order workflow can use that API. A visible mobile Live workflow then needs signed-device QA before the release can claim Live trading support.

Preparation on this draft branch now persists the selected execution exchange, explicit EUR spot pair, and real limit order type with a unique sending intent before exchange I/O. It validates the exact active spot market, precision and limits reported by the connected exchange, and rejects a response for another pair without retrying. Bitvavo EUR reconciliation requires complete, settled fill IDs and fee facts, preserves each booked fill's identity, and books net cash and position deltas only once, including bounded rebates. These paths are mock-tested only; a read-only, sanitized real Bitvavo/CCXT `fetch_order` payload must confirm the field contract. The exact-market Live gate remains active. Before lifting it, preflight and preview must bind the owner, current bot/setup/decision revision, exchange, pair, side, quantity, EUR price and one-use idempotency key; the execution route must constrain the supported exchange; uncertain or incomplete exchange outcomes need a read-only recovery path. Non-EUR Live orders additionally require quote-native cost and FX provenance storage.

An exact EUR manual preflight can now inspect the connected Bitvavo spot market and a dated quote without placing an order. Its response explicitly remains blocked while execution is gated; the web confirmation control stays disabled. The preflight also stores a five-minute, owner-bound checkpoint with the current bot/setup/strategy/market fingerprint, key fingerprint, decision and exact order intent. `not_persisted` and `verified.not_persisted` in the legacy response mean that no **order** was persisted; `preflight_record_persisted` reports the checkpoint separately. The candidate confirmation path now requires the checkpoint ID and conditionally consumes that checkpoint in the same transaction as one exact, owner-bound sending order. A retry of that order reads the local state without sending again. This code is dormant behind the unconditional exact-market Live execution gate. Decision insertion races, read-only exchange recovery for uncertain outcomes, and signed native UX still need review before lifting the gate. On 9 December 2026, an authenticated read-only probe with the user's connected Bitvavo key succeeded for balance, BTC/EUR spot market, order history, and `fetch_order` on an existing closed BTC/EUR order. The candidate's exact EUR fill parser accepted the real response in memory; no order or ledger record was created. This confirms one historical provider shape, not every partial, cancelled, or fee-currency variant.

Mobile Settings now exposes the existing server-side Bitvavo connection contract: it reads connection status, submits a key and secret directly to the authenticated API, clears both inputs after the attempt, and requires a separate confirmation to disconnect. An unknown status disables key submission until a successful re-read. No key is persisted on the device. For the first account-read QA, the user-facing instructions request a read-only key with trading and withdrawals disabled. A trade-enabled key must wait for the separate Live order acceptance. The displayed outbound Oracle IPv4 `134.98.150.125` was read back from that host on 9 December 2026; reverify and update this guidance before distributing an app build after a host/egress change. Key submission tests balance-read access only, not trading permission. Native iOS and Android bundle exports validate the screen wiring, but a real connection, IP allowlist, native device interaction, and any Live order remain untested until the product owner links Bitvavo.

## Current candidate

- The Expo app has an iOS bundle identifier, version/build number, opaque 1024 px icon, and EAS preview/production profiles.
- The native app offers email login, registration through the existing verified-email flow, and password reset through the existing email link.
- Settings offers an authenticated, password-confirmed account deletion **request** and shows its pending status. The backend records the request. This is not yet a completed deletion process.
- A local unsigned iPhone simulator build succeeded with Xcode 27.2. The login screen rendered and the public API health endpoint was reachable from the simulator. The unsigned build used a development-only in-memory SecureStore fallback because its Keychain entitlement is absent. A signed build must use native Keychain storage.

## Required before App Store submission

1. Complete account deletion fulfillment: review pending requests, safely stop or reconcile active bots and orders, remove associated account data, verify the result, and email completion. The request endpoint must not be described as deletion until this operational path has been implemented and tested. Keep a request audit that does not retain personal trading data after deletion.
2. Publish a factual privacy policy and support page on `fomoofficer.com`, link them from the app and App Store Connect, and complete App Privacy disclosures from the actual backend/mobile data flow. Business identity, support address, retention and third-party disclosures need an owner review.
3. Connect the Expo project and Apple Developer/App Store Connect account. `eas whoami` currently reports no login, and this machine has only an Apple Development signing identity. Produce a signed TestFlight build and verify its bundle ID, entitlements, Keychain, login, reset, account deletion request, push permissions, and core trading screens on a physical iPhone.
4. Configure the EAS project ID and push credentials before accepting native push. An Expo JS export and unsigned simulator build do not test APNs delivery.
5. Add App Store metadata, screenshots, review notes and a working reviewer account or full demo mode. Review the submitted product's subscription/payment behavior against the applicable App Store rules.
6. Confirm that the submitting Apple Developer account, legal entity, permissions, and distribution countries are appropriate for **Live financial trading**. Apple's review guidelines call for the financial institution providing trading services, relevant permissions, and a legal entity for regulated financial services. Obtain business/legal signoff before submission.
7. Disclose third-party AI data sharing and obtain the consent required by Apple's privacy rules before sending personal trading information to an AI provider.
8. Run independent QA and Security review of the authentication and deletion changes before merge or production rollout.

## Local validation commands

From `mobile/`:

```bash
npm ci
npm run typecheck
npm run lint
npm run test:chat
npm run smoke:ios
npx expo prebuild --platform ios --clean --no-install
cd ios && pod install
```

`smoke:ios` exports only the JavaScript bundle. `xcodebuild` on the generated workspace verifies an unsigned simulator build. Neither proves a signed archive or App Store approval.
