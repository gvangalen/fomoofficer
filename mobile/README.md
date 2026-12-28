# Fomo Officer mobile preview

Portfolio, Analyse and CFO use the existing authenticated APIs. Live is the
initial portfolio view; Paper remains selectable. The floating CFO button stays
available across pages, and the CFO tab shows saved updates and opens the same
conversation. Saved CFO updates appear only on the CFO tab; other pages keep
the floating chat shortcut. Profile settings remain accessible through the avatar.

## Local checks

Use Node 22 (EAS profiles pin 22.23.5), then run from `mobile/`:

```sh
npm ci
npm run typecheck
npm run test:chat
npm run lint
npm run smoke:web
npm run smoke:ios
npm run smoke:android
```

The platform smoke commands export JavaScript bundles; they do not compile
signed native applications. Installation applies a fingerprint-guarded adapter
for Expo CLI 54.0.28 and tar 8.1.9. This retains the security override and makes
Expo's template extraction compatible with tar's async input API. If the CLI or
source fingerprint changes, installation fails rather than silently patching
unknown code. Extraction and containment tests run in `test:chat`.

## Builds for physical phones

EAS is optional for local iPhone installation through Xcode. For downloadable
cloud builds, EAS is not linked to an account/project in this checkout. Choose the existing
Expo team/project and authenticate interactively; do not commit credentials.

```sh
npx eas-cli login
npx eas-cli init
npx eas-cli build --profile preview-device --platform android
npx eas-cli device:create
npx eas-cli build --profile preview-device --platform ios
```

`preview-device` produces an internal Android APK and an iOS device build.
iOS requires Apple signing and registered test devices. Follow the generated
EAS installation links. These builds connect to `https://fomoofficer.com` and
use normal account authentication. They are not App Store submissions.

## iOS Simulator build

An unsigned Release simulator build has been compiled with Xcode 27.2 and
CocoaPods. Local output, when retained, is
`.local-builds/FomoOfficer-ios-simulator.zip`; this is **not an iPhone IPA**.
With generated iOS files and pods available:

```sh
EXPO_PUBLIC_API_BASE_URL=https://fomoofficer.com xcodebuild \
  -workspace ios/FomoOfficer.xcworkspace -scheme FomoOfficer \
  -configuration Release -sdk iphonesimulator \
  -destination 'generic/platform=iOS Simulator' \
  -derivedDataPath /tmp/fomo-mobile-design-ios-build \
  CODE_SIGNING_ALLOWED=NO build
```

Expo 54's simulator launcher did not locate the Simulator app on this host's
Xcode installation; the direct Xcode build succeeded. Android Gradle compilation
has not been verified.

## iOS 27 and local iPhone builds

`with-ios-scene-lifecycle` migrates the generated Expo 54.0.38 / React Native
0.81.5 template to a single UIKit scene. It creates the window from UIWindowScene,
starts React Native there and forwards lifecycle and link events through the
existing Expo delegate. It refuses unknown versions/templates or conflicting
scene declarations. Review/remove this compatibility plugin when upgrading to
Expo's built-in scene support; see [Expo's scene migration guide](https://github.com/expo/fyi/blob/main/ios-scene-lifecycle.md).

A signed Release build has compiled and opened on a physical iPhone with iOS
27.2.1 using Xcode 27.2. Authenticated screen tests are recorded separately.
Local signing uses the developer team already configured in Xcode. A Personal
Team cannot provision push notifications; local UI-only tests can override
CODE_SIGN_ENTITLEMENTS with a temporary empty plist, without changing the app's
tracked notification capability. Such a build does not test push delivery.
No credentials, provisioning profiles or signing overrides belong in Git.

## Data and validation limits

Portfolio displays broker quantities and values when provided. Its chart uses
verified allocation percentages, with a reconciled cash/invested fallback when
asset allocations are unavailable. Unavailable daily returns remain unavailable.
Analysis formats prices in the selected market's actual quote currency. CFO
uses that selected pair on Analyse; Portfolio and CFO open without an implied
asset. Account changes reset the workspace and conversation draft.

Isolated browser checks at 390×844 and 320×740 use intercepted synthetic API
responses, never embedded demo data or production credentials. They cover
Live/Paper navigation, positive EUR analysis, contextual chat payloads,
neutral Portfolio/CFO chat, settings, reports, account-switch clearing and
horizontal overflow. Native bundle compilation does not replace device UI QA.

## Mobile glass surfaces

The floating bottom tabs, CFO shortcut, chat header and composer use a shared
decorative glass layer. iOS uses Expo BlurView; Android uses an opaque tinted
fallback to avoid the SDK 54 experimental Android blur path. Reduced
transparency also selects the opaque fallback. The layer never handles input.
Scrollable pages reserve bottom space for the floating navigation and shortcut.

## Analysis and bot details

Analysis includes direct catalog search, verified crypto-pair selection and
stock/ETF watchlist entries. Crypto workspace scores remain on a daily basis:
the exact-market backend marks other score periods unsupported. The indicator
detail chart separately supports day/week/month/quarter history and always
passes the selected market ID for crypto. Asset-wide legacy history is never
presented as another crypto pair's history. Exact-pair indicator management
uses the existing owner-bound configuration API, including weights, scoring
mode, custom score bands and confirmed removal.

Bots has capital/status filters, a CFO new-bot entry, and per-bot decisions and
recent transactions. A decision needs matching bot ID, symbol and known quote;
missing or contradictory pair provenance stays unavailable. These additions
do not introduce a native Live order execution flow.

## Trader page parity

See [PARITY.md](PARITY.md) for the current page capabilities, validation and
remaining gaps. Portfolio controls stay compact; the complete allocation editor
and trader profile live in Settings. Report PDFs use authenticated downloads and
private temporary native files, which are deleted after sharing.
