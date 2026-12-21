# Independent QA — scoped mobile release identity

**Verdict: ACCEPTED_SCOPED_RELEASE** for deployed identity, source parity, the previously measured mobile gates, and bounded native layout. This is not authenticated production CFO runtime acceptance, a broad feature parity verdict, or a fresh content verdict.

## Exact deployment identity

Independent read-only verification at 2026-12-21T21:18:27Z:

- TLS-validated `GET https://fomoofficer.com/api/health`: HTTP 200, certificate verification result 0, `status=ok`, `app_env=production`, `build.service=backend`, `build.commit_sha=2d8951faf3de2145ce979e2b6767bb1d5515693e`, `build_time=2026-12-21T21:15:17Z`.
- TLS-validated `GET https://fomoofficer.com/build-info.json`: HTTP 200, certificate verification result 0, `service=frontend`, `commit_sha=2d8951faf3de2145ce979e2b6767bb1d5515693e`, same build time.
- Fresh `git ls-remote origin refs/heads/main` returned exactly `2d8951faf3de2145ce979e2b6767bb1d5515693e`.
- The reviewed candidate `de51093a4f6be086e914cd65901d03c0ec362ae1` has no tracked difference from `origin/main` in mobile, backend, frontend or ops. Backend and frontend also match the earlier `17e12de1491185be29f0c57d16ccd7429caf9591` source exactly. Candidate worktree was clean.

PR CI `50895632795`, main CI `50897860317`, and Auto Deploy `50900744598` SUCCESS are Build-provided workflow evidence. QA independently checked the resulting public SHA and remote main; it did not authenticate to GitHub Actions or re-run deployment. Build's earlier public JSON proof is retained unchanged at `/tmp/mobile-final-builds-20261221/live-proof.json` (SHA-256 `9f7f681703f8d46aa75c17387c2e64203a4d161dd7e81cf84eddf23085bc0d34`). QA's fresh read-only JSON artifacts are `qa-health.json` (SHA-256 `0d2bb9b9593e8040293a5f455a4b0ec9cacf91596b84d72b1c762d9613be1f87`) and `qa-build-info.json` (SHA-256 `6cbf8d71d14bdfe517759966cd0fdaf075255de9458b3c40999f94a1939a3ed9`) in that directory.

## Carried independent source and native evidence

- Exact candidate source QA: `mobile` typecheck PASS; lint PASS with 0 errors/80 existing warnings; `test:chat` 123/123 PASS. Five-file diff reviewed without blocker. `/tmp/mobile-final-builds-20261221/independent-qa.md`, SHA-256 `2135949bb8aa4c736e1f584cbd3177df999b703c6a9eaeceefbcb04bd10b4885`.
- Android Release APK SHA-256 `6cb5442a443a1ee8316f2d42ec74464191d0c8fa82059953e091fe2a0a6b7c4f`; installed package `versionCode=2`, `versionName=1.0.0`. QA inspected Login/email/password keyboard at 320×640, 393×786 and 432×864 dp without entering credentials. Inputs stayed above keyboard; 320-dp login button required keyboard dismissal. Emulator was restored to physical 320×640 and Login foreground.
- QA independently viewed the connected iPhone 17 Pro/iOS 27.2.1 CFO conversation through Device Hub with keyboard open: composer plus/send controls remained within width and above keyboard, with no overlapping second bottom navigation. QA did not touch or message the phone. The screenshot does not itself show the iOS build number; installation/signature identity is Build evidence. `/tmp/mobile-final-builds-20261221/final-native-qa.md`, SHA-256 `95e76148fde6582b30bd820c5c4d6f88b83ffb1681b153f9942ba764d38f8467`.
- Build's separate physical Portfolio, Analyse chart and Bot detail layout observations are retained in `/tmp/mobile-final-builds-20261221/physical-observations.md`. QA did not independently repeat those taps or validate their data content.

## Limits and safety

No production account login, new CFO message, order, bot activation, preference write, protected runner or sealed fixture was used in this release check. The earlier **ACCEPTED_LOCAL** old/new conversation sync matrix on identical application runtime is separate local evidence; it does not establish production answer quality. Known broader CFO content issues remain outside this release scope. Expo platform exports, signed package creation, and physical iPhone installation were handled by Build; QA's direct native checks were limited to the screens above. No general Android post-login or iOS functional journey is claimed.
