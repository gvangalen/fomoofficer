# Bots Live default

Application source: `56fdb4633`, draft PR #1791.

AutomationScreen initializes capitalFilter to Live instead of All and orders its existing controls Live / Paper / Alle. Existing capital/status predicates and bot details stay unchanged. The separate Alle trades view is unchanged.

- TypeScript and Expo lint pass (0 errors / 80 existing warnings); diff whitespace check passes.
- Independent read-only QA found no blocker in the two-line source change and confirmed the visible bot list/details use the capital filter. This was source review, not independent native runtime acceptance.
- Signed iOS Release build and strict codesign verification pass. Native JS bundle SHA256: `36a976016d19c686f2627c17c60feb1591c26b9d8df4edcdf95ce32170f4aa50`.
- devicectl confirmed install/launch on the physical unlocked iPhone 17 Pro / iOS 27.2.1, preserving the existing session. Build directly observed the first Bots opening selected Live, correct control order, a Live bot, switching to Paper showing the different Paper bot, switching to Alle, then returning to Live. No bot setting, activation, deletion, order or message was invoked; automatic loading calls were not network-audited.
- No main merge or production deployment. Earlier validation remains scoped to its documented source.
