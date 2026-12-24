# Independent build6 native artifact QA

Verdict: **ACCEPTED_LOCAL_ARTIFACT** for source428420667fe26a16efe4f3ab83ce21b6f4339326; no scoped blocker.

Independently checked exported IPA and unpacked app, rather than relying solely on Build proof. Strict/deep codesign succeeds (exit0); app identifies com.fomoofficer.app version1.0.0 build6, iPhone/iPad device families1/2, team6Z4CZM4X5Q. Signed and profile entitlements match build5 exactly, including development get-task-allow=true and unchanged keychain entitlement state; no APNs entitlement. Profile has one registered device and expires2026-12-26T12:06:47UTC. No device identifier copied.

IPA CRC check passed; all78 payload files match the inspected unpacked app. Archive/export JS bytes match. IPA SHA256 da1b579f4c21670aed7ca33200953e9e928ada335885985b101c73aa60103dde; JS SHA256 d0d3b4cb09693589eade859d41317ffe4cb87bffb836cc27511f02706f63fe63.

Archive log names current worktree/mobile/index.ts and --dev false. All five frozen source hashes match prior final QA and the Build source record. Compiled bundle contains new unified-goal and refresh-required keys. Production HTTPS origin present; retained pre-Hermes configured API origin is https://fomoofficer.com. Known local fixture/preview origins absent from Hermes bundle; ATS arbitrary loads is false. Expo CLI resolves through the retained dependency symlink but explicitly compiles the current app entrypoint.

This is development signing, not TestFlight/App Store/push-notification acceptance. No install or physical UI success implied; no production requests/account inspection/order/message/settings writes. Build6 device installation and public deployment identity remain separate gates. Prior build5 installation evidence does not establish build6 installation.

Sanitized independently collected proof: /tmp/mobile-1806-build6-independent-artifact-proof.json
