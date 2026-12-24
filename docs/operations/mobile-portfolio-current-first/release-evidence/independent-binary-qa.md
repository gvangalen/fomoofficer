# Independent PR1806 signed iPhone artifact QA

Verdict: ACCEPTED_ARTIFACT for the authorized registered-device development test installation, app1.0.0(5). This is not App Store, TestFlight, APNs/push or physical UI acceptance. Source provenance pin supplied by Build:fa93a261cfb06a36283fc437fab479acdb472e60, already independently reviewed for source composition.

Independently inspected exported IPA and app at /Users/gvangalen/.codex/artifacts/mobile-1806-release-20261224/export/FomoOfficer.ipa and export-unpacked/Payload/FomoOfficer.app, compared with accepted build4 archive.

Checks:
- ZIP integrity passes. All78 exported IPA payload files match the unpacked installation app exactly; no stale/mismatched payload file. codesign --verify --deep --strict exits0 on new app and prior build4.
- Bundlecom.fomoofficer.app, version1.0.0/build5, device families1/2. Signed application identifier6Z4CZM4X5Q.com.fomoofficer.app and team6Z4CZM4X5Q match the prior build. Signed entitlements, profile entitlements and keychain-group state are exactly equal to build4; no explicit keychain-access-group expansion. get-task-allow=true remains appropriate to this development profile; no aps-environment.
- Profile expires2026-12-26 12:06:47UTC and has one registered device. Decoded profile only in memory; no device identifiers, certificates or credentials copied into this report/proof. iPad orientation metadata equals build4. ATS arbitrary loads remainsfalse.
- IPA SHA256d5b9408b3d3613164927b7c362d3f0ce444de3ff8066f3682d8023fc6db463cb. Embedded JS SHA256b5efa8fca959ebcfe263deadf8119511ebd800c4b66347098bfe1ec35e0fb02a. Both match Build proof; archive and export JS match.
- Archive log uses the expected mobile-portfolio-current-first worktree's mobile/index.ts entry point, Release configuration and --devfalse. Its retained pre-Hermes bundle contains the reviewed cash-summary implementation and i18n keys; both DEFAULT_API_BASE_URL and configuredApiBaseUrl resolve to https://fomoofficer.com, forceRemoteDevApi=false. Exported Hermes bundle contains production HTTPS and no known local test API origins. This is build-log/content provenance, not an embedded git-SHA attestation or independent reproducible rebuild.

Sanitized detailed proof: /tmp/mobile-1806-independent-binary-proof.json. No production, authentication or account inspection performed. No installation/launch done by QA at this stage. Build may perform the already authorized normal in-place installation without uninstalling or erasing existing app data; installation/launch metadata and the eventual immutable web release remain separate verification steps. Profile expiry stays a development-build limitation; no new native behavior/fonts/clipping/rotation/push/store acceptance is implied.
