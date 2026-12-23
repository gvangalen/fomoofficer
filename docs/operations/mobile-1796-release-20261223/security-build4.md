# iPhone/iPad test IPA security check — build 4

- IPA: `export/FomoOfficer.ipa`; SHA-256 `e2e8788c75955d918f98a3a61d2415898cee3f2e9ebe40542e1d263ee0adce6a`. ZIP integrity passes.
- Exported payload passes `codesign --verify --deep --strict`; Apple Development signer, team `6Z4CZM4X5Q`, bundle/app ID `com.fomoofficer.app` / `6Z4CZM4X5Q.com.fomoofficer.app`.
- Version `1.0.0` build `4`; device families iPhone and iPad.
- Development profile: same app ID, one registered device, expiry `2026-12-26 12:06:47 UTC`; `get-task-allow=true`, no APNs entitlement. This is a limited device-test artifact, not store or push acceptance.
- ATS disallows arbitrary loads; existing local-networking allowance remains. Embedded JS SHA-256 `4f19ca7d84246ea7e9fe299a01f6a53ea0be7d2026b9fc0760998a4fc91a6278` contains `https://fomoofficer.com` and no local test API origins at 18001/18094, localhost:8000, or 10.0.2.2:8000.

Scoped verdict: no binary security blocker for the authorized registered-device installation. This review made no production requests or account changes.
