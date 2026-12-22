# iPad/iPhone development IPA security check — 2026-12-22

Candidate source: `63837535e43c60c318af2be2d10b0dbd93cc123d` (clean tracked worktree).

- IPA: `/tmp/mobile-ipad-release-20261222/export/FomoOfficer.ipa`.
- SHA-256: `b91f717e5283b27b86efb4338c97c573e481a8098533fb88a6af8b12923e210a`.
- Exported payload passes `codesign --verify --deep --strict`; signed by Apple Development, team `6Z4CZM4X5Q`, bundle `com.fomoofficer.app`.
- Embedded development profile has exact app ID `6Z4CZM4X5Q.com.fomoofficer.app`, one registered device, expiry `2026-12-26 12:06:47`. Entitlements include `get-task-allow=true`; no `aps-environment` entitlement. No push or store-publication acceptance follows.
- App version `1.0.0`, build `3`, device families iPhone and iPad; iPad has four supported orientations.
- ATS disallows arbitrary loads; local networking is allowed by the existing build configuration.
- Exported `main.jsbundle` SHA-256 `9b197f2a1028e602c7e84ea91af3494b2317874d880930ea64dd38bf015ad20f`, byte-identical to archive bundle. It contains `https://fomoofficer.com` and no localhost, 127.0.0.1:8000/18001, or 10.0.2.2:8000 API URL.

Scoped verdict: no binary security blocker for the authorized device installation. This is a limited development-signed test artifact, not an App Store or push-capable release. No production requests or account changes were made in this review.
