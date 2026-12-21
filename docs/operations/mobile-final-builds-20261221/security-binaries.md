# Independent Security handoff — test binaries

Source de51093a4f6be086e914cd65901d03c0ec362ae1. Existing Security Agent reported no blocker for limited native device testing.

Android APK SHA256 6cb5442a443a1ee8316f2d42ec74464191d0c8fa82059953e091fe2a0a6b7c4f. apksigner v2 valid, Android Debug signer, com.fomoofficer.app/versionCode2/min24/target36; manifest not debuggable, no cleartext/networkSecurityConfig override.

Exported iPhone IPA SHA256 af5d069f9c52809c4adebadbab765671849116620bce8061d2e047ebf75ba96a. Exported payload codesign deep/strict valid, com.fomoofficer.app/build2, Apple Development team6Z4CZM4X5Q. JS bundle identical to signed archive. App/profile exact appID, one registered device, expiry2026-12-26T12:06:47Z, get-task-allow=true, no aps-environment. ATS arbitrary loads=false, local networking=true.

Both embedded JS bundles contain HTTPS production origin and no localhost/127.0.0.1/10.0.2.2 API URL. Existing SecureStore/Keychain token boundary unchanged. These are development/sideload test artifacts; push and store distribution are not accepted. No production requests or private-key extraction in this review.
