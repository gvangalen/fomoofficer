# Four shared mobile UX improvements

Frozen application source: c9c80dcbe4bf8a6b4d08ad1bbde342744e59c9c6.

## Scope

- Compact mobile headings replace duplicate workspace introductions; information controls retain explanatory text. Static workspace Active badges are removed; actual plan/bot/account statuses remain.
- Resource feedback distinguishes initial loading, refresh, failed retrieval and retained prior data. Times explicitly mean retrieval time, not market freshness or execution state.
- The glass entry is an honest open-chat control with opt-in input focus after Modal.onShow. Existing conversation and page/pair context remain; no automatic sending.
- Shared safe-area/keyboard geometry controls content clearance, composer and tabs. Chat controls have explicit accessible labels and larger targets; segmented controls expose selection.

No backend, auth, trading, confirmation or provider contract changed.

## Validation

- TypeScript pass; lint zero errors and 79 existing warnings.
- Mobile test suite: 115 passed. Four new tests cover safe-area/keyboard clearance and truthful retrieval feedback.
- Explicit local API18001 web export and Android platform export pass. Android export does not establish native-device acceptance.
- Signed iOS Release build and strict codesign verification pass; installed/launched on physical iPhone17Pro/iOS27.2.1, existing session retained.
- Native JS bundle SHA256: 9af76e0350ad5e0e99d69d92f4e1f45c65ec9c6ad4884a787463603b5c830950.
- Local web JS SHA256: 3e6503f139d6384b23760ff2e5fc798d7f985d01a38907be9d2acfb8382f6fc5.

Independent Architecture found no scoped source blockers. Independent QA accepted all seven routes at320/390px: no horizontal overflow, chat focus after normal modal animation, closing restores entry, last Settings row above fixed chrome. Synthetic browser larger text remained bounded; this does not establish native Dynamic Type. NonGET/nonlocal API requests were blocked during the visual run; no business writes or messages.

Build directly viewed Portfolio, Analyse, Mijn Plan, Bots, CFO, Report and Settings on the installed iPhone. The user opened chat/keyboard; Build observed the focused empty input above the keyboard and closed it without sending. Compact headings, Analyse information toggle, loading/retrieval feedback, report loading state and bottom Settings clearance were observed. Device returned to Portfolio. No settings/notes save, generation, import, allocation confirmation, activation or order was performed; ordinary background reads were not separately audited.

## Limits

Native VoiceOver, larger OS text, dark mode and Android device runtime remain unverified. These bounded UI checks do not establish general CFO-answer acceptance or independent FINN production QA. No main merge or production deployment. Portfolio summary reordering and broader Settings hierarchy changes were outside these four points.
