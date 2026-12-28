# Independent Portfolio editor build7 artifact QA

Verdict: **ACCEPTED_LOCAL_ARTIFACT** on exact source d4255caadede488135b6e6cdf3a16160cd076fae.

Independently parsed exported app Info.plist, decoded embedded provisioning profile in memory and checked codesign entitlements. Strict/deep codesign exit0. Expected bundle com.fomoofficer.app, version1.0.0, build7, device families1/2, team6Z4CZM4X5Q verified. Signed and profile entitlements equal build6; keychain state unchanged, get-task-allow=true, no APNs. Registered device count1; profile expires2026-12-26T12:06:47UTC. No private device identifiers/certificates retained in proof.

All78 IPA payload files match unpacked inspected app, ZIP CRC passes, archive/export main.jsbundle bytes equal. IPA SHA25682344e4bdbcb9a9123c50573a8e67445244265a0436bc0b21124292ba79df1ce; JS SHA256835f67b2aba0f4ca633d2082aebdbd7210c5db84260bc122d74e42fbca1ba0d4.

Eight frozen mobile source/config/test hashes match the Build source record and previously reviewed d425 source. Archive log identifies this worktree/mobile/index.ts and --dev false. Compiled bundle contains editAllocation and returnToPortfolio keys. Production HTTPS origin found; retained pre-Hermes bundle confirms production default and configured base URL. Known local fixture/preview origins absent from Hermes; ATS arbitrary loads=false.

This is a development artifact gate, not TestFlight/App Store/APNs validation, installation identity, physical field/keyboard/close behavior or real backend persistence. No account data, production action, protected runner, product change, mainmerge or deployment performed. Native artifact doesn’t imply other CFO/backend quality acceptance.

Sanitized independently collected proof: /tmp/mobile-portfolio-editor-build7-artifact-proof.json
Proof SHA2560d62cabb4f0636016ea5f6b76104faf907e18869f598c9fe041a4bc0225a5791.
