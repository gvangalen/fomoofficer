# Indicator card layout

Final application source: `1313ca1092948f483b5564964b1137b3fc3646a1`, draft PR #1791.

Market, Macro and Technical share the same bounded indicator layout. Names wrap beside a fixed 44px options target; values, full assessments and wrapping statuses occupy separate lines. Section headers can wrap. Explicit 12px horizontal/vertical insets override the shared blend surface's 4px axis styles. StatusChip wrapping is opt-in; its default elsewhere is unchanged. Data, calculations and action handlers are unchanged.

## Validation

- Final source: TypeScript, Expo lint (0 errors / 80 existing warnings), web export, signed native Release build and strict codesign verification pass.
- Android bundle export passed on predecessor `e374687e0`; final source only adds explicit card padding axes. No final-source Android native acceptance claim.
- Final native JS bundle SHA256: `7d33d065dea573086ae79c01ec1981b8084bd64fb9a4a3b40dd1fd12b0e6360e`.
- devicectl confirmed installation and launch of `com.fomoofficer.app` on the unlocked physical iPhone 17 Pro / iOS 27.2.1, preserving the existing session.
- Build directly viewed final-source Macro rows on the phone: values, multiline assessments and statuses remained inside the inset card. Opening and closing a detail also worked. Market, Macro and Technical rows had been directly viewed on predecessor e374 with the same stacked layout before the final inset correction. No hide/save/message/order/activation was invoked; automatic loading calls were not network-audited.

## Independent targeted QA

PASS on exact final source `1313ca109`. At 320px and 390px, synthetic long indicator names, values, assessments and statuses remained within all three cards. Content bounds were x25..295 and x25..365 respectively; document widths equalled the viewports. Wrapping statuses measured 48px / 32px tall. Options targets measured 44x44px, opened only the action menu and closed without changes; row taps opened the matching detail.

The isolated workspace had no existing indicator rows. QA injected synthetic rows into a GET response in the local web export, rather than claiming real-source indicator correctness. All non-GET API attempts were intercepted before reaching the isolated backend; no backend writes occurred in this QA run. Screenshots retained locally at `/tmp/mobileqa-indicator-320.png` and `/tmp/mobileqa-indicator-390.png`.

Native OS larger-text settings and dark-mode native rendering were not tested. No main merge or production deployment was performed. Earlier evidence remains scoped to its recorded source; this is not FINN content or trading acceptance.
