# Independent QA — final native build 2

**Scoped verdict: ACCEPTED_NATIVE_LAYOUT for the measured login/keyboard and visible iPhone chat layout.** This does not constitute a login, CFO-content, bidirectional-sync, production, or full device matrix verdict.

## Identity and method

- Candidate source: `de51093a4f6be086e914cd65901d03c0ec362ae1`; pre-native read-only QA is recorded in `/tmp/mobile-final-builds-20261221/independent-qa.md`.
- Android Release APK: `mobile/android/app/build/outputs/apk/release/app-release.apk`, SHA-256 `6cb5442a443a1ee8316f2d42ec74464191d0c8fa82059953e091fe2a0a6b7c4f`.
- Independent ADB package inspection on `emulator-5554`: `com.fomoofficer.app`, `versionCode=2`, `versionName=1.0.0`, foreground `MainActivity`. Emulator density 160 dpi, original physical size 320×640. No login or text submission was performed.
- The physical iPhone build 2 installation/signature is root-owned evidence. QA independently viewed its current screen read-only in Device Hub; the screenshot itself does not display its bundle build number. QA did not operate or change the phone.

## Android Release layout

At each size, the installed Release opened the normal Login form and the keyboard could be invoked by focusing the email and password fields without entering credentials. Screenshots are under `/tmp/fomo-android-toolchain-20261221/`.

| Emulator override | Result | Representative screenshots |
| --- | --- | --- |
| 320×640 dp | Email and password fields remain visible above keyboard; password field bottom about y378 and keyboard starts about y380. The login button is below the keyboard while it is open, but becomes visible after keyboard dismissal. No field clipping or horizontal overflow. | `final-build2-login-320.png`, `final-build2-email-keyboard-320.png`, `final-build2-password-keyboard-320-settled.png` |
| 393×786 dp | Both fields remain visible. With password keyboard, login button bottom about y498, above keyboard top about y510. No horizontal overflow. | `final-build2-login-393.png`, `final-build2-email-keyboard-393.png`, `final-build2-password-keyboard-393-settled.png` |
| 432×864 dp | Both fields and login button remain visible above the keyboard after animation settles. No horizontal overflow. | `final-build2-login-432.png`, `final-build2-email-keyboard-432-settled.png`, `final-build2-password-keyboard-432-confirm.png` |

The 432-dp resize briefly yielded stale accessibility coordinates and an animation-frame screenshot; the verdict uses settled screenshots. After testing, `wm size reset` restored physical 320×640, the keyboard was dismissed, and `MainActivity` was left foreground on the Login screen (`final-build2-restored-320.png`). No account was authenticated on Android.

## iPhone read-only observation

On the connected iPhone 17 Pro with iOS 27.2.1, the existing CFO conversation and history were visible. With the native keyboard open, the composer, plus control and send control were above the keyboard and inside the phone width; there was no second bottom navigation overlapping the keyboard. This was observed through Device Hub only. No chat message was sent and no gesture was performed by QA.

## Boundaries

The prior local old/new conversation sync acceptance on identical application runtime is carried over as separate evidence in `/tmp/mobile-cfo-answer-repair-20261221/independent-qa.md`; it was not rerun on this final Release build and is not production CFO-content acceptance. Android actual credential submission, post-login flows, accessibility font scaling, rotation, iPhone keyboard behavior beyond the observed screen, and signed-package identity on the visible iPhone screenshot remain untested here. The 320-dp login button requires keyboard dismissal before tapping, a minor usability limitation rather than an input-overlap failure.
