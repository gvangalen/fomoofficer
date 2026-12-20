# Physical iPhone visual review

Device: physical iPhone 17 Pro, iOS27.2.1, light appearance. Reviewed through Device Hub using CUA; this is Build's user-requested device inspection, not independent FINN production QA or functional trading acceptance.

## Observed on installed application0761bf1e0

- CFO/feed: existing long conversation titles occupy bounded two-line rows; dates are left-aligned below their titles, with icons/chevrons inside the viewport. The white page base and fixed glass composer/navigation remain readable.
- Mijn Plan: setup and its linked strategy appear together. Tapping the strategy opens the matching populated strategy editor; closing without save restores the list. Tapping the setup opens its populated setup editor. Header, close button, wrapping choice controls, save/cancel buttons fit; both editors were closed without saving.
- Bots: list names/status/details controls fit. The selected bot's details, decision area, backtest controls and information tiles fit in the viewport. The bottom has Bot bewerken and the fixed composer, without the duplicate inline CFO-explanation CTA. No backtest, order review, activation or save was invoked.
- Page/header bases were visually checked on Portfolio, Analyse, Mijn Plan, Bots, CFO/feed, Report/Reflection and Settings. They use the neutral white base. Semantic selected/status colors and the existing branded report hero remain distinct intentionally; this does not claim that every control or branded panel is white.
- One residual neutral-card inconsistency was found: Portfolio's allocation proposal still had a pale-blue fill.

## Scoped correction and recheck

Application source `7cc4e35ac70cce04f662e611018b9a5099328812` changes only the proposal panel's border/background to the standard theme border/surface in `PortfolioPreferencesCard`. No data, dimensions, state, handlers or APIs changed. Independent QA performed a targeted read-only source review and found no blocker; it did not claim a new native test.

- TypeScript, lint (0 errors / 80 existing warnings) and web export pass. No redundant functional tests were added for this color-only correction.
- Signed iOS Release build passes strict codesign. Native bundle SHA256: `c300ecf512765150a6b6536a67f064e30924e4a9d6ed9b63e18d685b92fc7894`.
- `devicectl` confirmed installation and successful launch of `com.fomoofficer.app` on the unlocked connected phone. Existing authenticated session was observed retained.
- CUA inspection after reinstall directly confirmed the allocation-proposal panel now has a white neutral fill and standard border. The app was left open on Portfolio.

## Boundaries

The seven-page observations above were made on0761; the only subsequent application delta is the proposal panel's two color properties, directly rechecked on7cc4. Physical dark mode, keyboard entry, financial calculations, provider answers and full trading workflows are outside this review. No explicit message send, preference confirmation, plan/bot save/delete, backtest, activation or order action was performed. Automatic app loading requests were not network-audited, so the session is not claimed completely write-free. Account screenshots/financial content are not committed to this report.

This supersedes earlier artifact-installation-pending notes for this mobile draft. No main merge or production deployment was performed.
