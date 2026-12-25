# Portfolio editor corrections — iPhone build 7

User scope: fix the three observed editor usability issues and install the latest native build for testing. This is a local native/client delivery, with no main merge or web/production deployment. Base is the definitive diagnostic source main3f3b154d5097251e8d80555e4d792b617aebebf1; backend8a157908a0f415f86b484a734971703a575d1ece, frontend, ops and workflow bytes remain unchanged.

## Changes

- Saved allocation inputs have visible Cash, Stocks/ETFs and Crypto labels, in a compact aligned row. Existing accessibility labels, numeric inputs, validation and explicit-save path remain.
- An existing saved goal uses translated edit-allocation copy; an unsaved CFO proposal keeps proposal copy. New copy is present in Dutch, English and German.
- Opening the editor from Portfolio carries a one-shot return flag. Closing returns directly to Portfolio. Ordinary Settings entry and the trader editor stay in Settings. The return source survives route-parameter consumption but is cleared after use/manual entry. Busy saving still prevents closing and route consumption; queued entry is processed after saving.

## Measured validation

Application source d4255caadede488135b6e6cdf3a16160cd076fae. All six canonical mobile gates pass: typecheck, lint (0 errors/78 existing warnings), test:chat151 tests, Expo web/iOS/Android exports. Independent source QA:26 targeted tests passed, NO_BLOCKER_SOURCE. Navigation tests run the actual Settings prelude/effects/handlers with deterministic hook/navigation doubles; they cover both environments, one-shot return, ordinary Settings, trader editor, busy close and queued route entry. These doubles do not prove physical navigation or backend persistence.

A synthetic React Native Web server-rendered view of the actual editor was visually inspected at320/390-width equivalents; labels and inputs fit. This is presentation evidence only, not a simulator/physical keyboard check.

Real signed iOS Release archive/export succeeded. Strict codesign, appID/version1.0.0build7, families1/2, production HTTPS and absence of known local test origins passed; compiled new copy and route property are present. Independent artifactQA ACCEPTED_LOCAL_ARTIFACT. Signing/team/profile/keychain match build6; the existing development profile still expires26December. No APNs/store/distribution acceptance is implied.

Build7 installed normally in place and launched successfully on the connected iPhone. An independent filtered app query confirms1.0.0build7; installQA ACCEPTED_INSTALL_METADATA. No uninstall/data erase, preference change, order or bot action was requested. Actual build7 physical label/return/keyboard behavior is left for the user's requested testing; installed metadata is not promoted to that acceptance.

No production account identifiers, target percentages, portfolio values or physical screenshots are published here. Detailed native logs/IPA remain in the local private artifact directory. Historical CFO-content/diagnostic failures remain separate. The other task retains its main/deploy/production-QA slot; this client branch is not silently integrated into it.

## Post-install read-only screen observation

The new build opened the existing Portfolio session. One initial observation showed the generic overview-load error while a separate coordinated backend activation was in progress; public health/build-info reported the newer backend source. The next passive physical screen observation showed the portfolio figures/chart loaded again. No manual refresh, auth inspection, preference write or native code repair was performed for this observation, and no causal conclusion is inferred from timing. This does not broaden physical navigation or backend acceptance.
