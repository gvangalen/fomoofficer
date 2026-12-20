# CFO reports placement

Application source: `9a08dc362`, draft PR #1791.

Report navigation now appears immediately after the CFO title/subtitle, before tabs, feed and conversation history. Setup and Settings shortcuts are removed from this screen. The duplicate Open your conversation footer button and its associated hint/translations/styles are removed. The existing Conversation tab, global composer and destination routes are preserved.

- TypeScript, Expo lint (0 errors / 80 existing warnings) and diff whitespace check pass.
- Independent read-only targeted QA found no blocker: correct ordering, Report navigation preserved, requested shortcuts fully removed, conversation/global composer and routes preserved. This was source review only.
- Signed iOS Release build and strict codesign verification pass. Native JS bundle SHA256: `a9ffe39672360794adde9ea594a149e71c01e94d2502c8148663705be60ca11f`.
- devicectl confirmed installation and launch on the unlocked physical iPhone 17 Pro / iOS 27.2.1, preserving the existing session. Build observed Portfolio after launch. Device Hub remote taps then failed twice with `noWindowsAvailable`, including after raising/re-reading the window. Therefore final-source CFO layout and Report navigation are **UNVERIFIED on native**; successful install is not runtime acceptance.
- No report/settings/chat/trading action was completed through UI. Automatic loading calls were not network-audited. No main merge or production deployment.
