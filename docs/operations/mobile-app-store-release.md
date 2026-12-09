# Fomo Officer iOS App Store release

Status: candidate work in progress. This document does not declare App Store readiness.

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
6. Confirm the submitting Apple Developer account and distribution countries are appropriate for the app's financial-trading features. Apple's review guidelines call for the financial institution providing trading services, relevant permissions, and a legal entity for regulated financial services. Document whether this release is advisory/Paper-only or exposes Live execution, and have the business/legal owner approve its scope before submission.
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
