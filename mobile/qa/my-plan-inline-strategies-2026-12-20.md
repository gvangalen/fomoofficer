# Mijn Plan — inline strategy management

Application source: `4f73cb9180b16a89050df160b60c63e2828dd69a`, on the mobile draft branch for PR #1791 (base main `f5f3bfa73d817a757cbe84a5e07fb313f43026ff`). This preserves the earlier Analyse single-card and footer changes.

## Behavior

Mijn Plan has Setups and Strategieën tabs. The existing strategy query, details, editor, explicit delete confirmation and API are reused through `StrategyManager`. The separate manage-strategies link is removed; the CFO shortcut opens the strategy tab on Mijn Plan. The old hidden Strategy route remains a compatibility wrapper.

Successful edits/deletes refresh the strategy list and parent plan resources. Failed loads do not show stale strategy rows. Manager callbacks are guarded against unmount, deletion is single-flight, and editor writes recheck their mounted scope after freshness reads. The strategy editor cannot close its sheet during a save. Plannotifications explicitly select the Setups tab so their context is visible after a CFO shortcut to strategies.

## Build validation

- TypeScript passes; Expo lint has 0 errors and 80 existing warnings.
- Existing mobile tests: 111 passed, 0 failed.
- Web, iOS and Android Expo exports pass. Platform exports alone are not native/device acceptance.
- Signed iOS Release build succeeds; strict codesign verification passes. The connected iPhone accepted installation of `com.fomoofficer.app` and `devicectl` reported a successful launch. No native Mijn Plan screen inspection is claimed by this installation check.
- Native JS bundle SHA256: `691fdebec3f28a7ec083c356cba044e44706705354ff36c88982921386c5b04b`.
- Build's temporary component harness `/tmp/my-plan-editor-race.cjs` exercises the actual transpiled editor with deferred freshness reads and mocked API writes: setup and strategy unmount each cause zero deferred writes; mounted saves each cause exactly one write after two save taps. Four scenarios pass. This is diagnostic Build evidence, not independent QA or a production test. Harness SHA256: `e45107ed05bc85c213039d1844d0ba9d8966805ce5a2fba924b5071097244899`.
- Independent Security re-review: the deferred-save P2 is closed; owner-bound backend CRUD and deletion consent remain intact.
- Independent Architecture re-review: the notification-tab routing blocker is closed; the component extraction reuses existing boundaries.

## Independent runtime QA

Independent QA verdict: **PASS in the scoped isolated local environment**.

- At 320/390px: tabs, list, details, new/edit sheet, CFO shortcut to strategies and return, search and empty results work. Document widths equal viewport widths (320/390), with no horizontal overflow.
- Real backend CRUD: missing-setup validation blocks creation; POST strategy returns 200 with owner readback of its setup and amount; edit cancellation leaves the stored record unchanged; PUT returns 200 and a reload shows the edited name/amount; delete cancellation preserves it; confirmed DELETE returns 200 and owner readback confirms removal. The temporary strategy was cleaned up.
- A deliberately failed read-query displays an error and working retry. Raw `Failed to fetch` copy is an existing polish gap, not a new flow blocker.
- Notification route selection and prewrite scope guards received source inspection. Independent runtime QA did not separately exercise the deferred-save race; Build's diagnostic harness is recorded above.
- Web screenshots retained locally: `/tmp/mobileqa-myplan-strategies-320.png` (SHA256 `137f635a0caeeb6c14b2cd343fed1983f6978eb22477cf13d26ff5a37fb3bfb2`), `/tmp/mobileqa-myplan-strategies-390.png` (`c3a63ba9cea3cab74c404a2d47d0c3aa135aa10a35ac498ac856a79fff5ba3de`), `/tmp/mobileqa-myplan-editor-320.png` (`3bec2a55272f761da5c6041c314637ea52e711de3ccba035cb6353e1b1d4eea5`).

The interactive web CRUD tests use disposable local accounts on API18001/PG55434/Redis56381, with no bot activation or order execution. The separately installed native app retains its existing production API configuration; automatic loading requests were not audited by the installation/launch check, and no explicit configuration save or order was invoked there.

No main merge or production deployment is part of this followup. Device installation and device-specific screen inspection must be reported separately from local web tests.
