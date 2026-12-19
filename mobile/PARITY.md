# Mobile trader pages

This preview uses the existing authenticated product APIs. The scope includes trader pages and role-protected administrator tools. It is not a production or
store release.

| Page | Available in the mobile client |
| --- | --- |
| Portfolio | Live default, Paper option, broker holdings and values, verified allocation chart, value history, bot positions/trades, compact CFO allocation proposal and explicit confirmation, cash alert, confirmed cash target comparison, confirmed transfers between own Paper bots |
| Analyse | Watchlist and catalog search, asset categories, verified crypto market selection, actual stock quote currency, exact-market indicators/weights/scoring rules and removal, source times, day/week/month/quarter history |
| Plan | Saved setup list/details, create/edit, all four score conditions, daily/weekly/monthly DCA calendar or benchmark trigger, links to strategies |
| Strategies | Saved strategy list/details, create/edit/delete, fixed sizing and custom curves, entry/stop/targets, stale-edit checks |
| Bots | Capital/status filters, existing configuration and risk acknowledgement controls, own decision reasons and recent trades, new-bot entry through CFO |
| CFO | Updates only on this page, conversation history/new conversation, global contextual chat, restored pending proposals, explicit review/confirm/cancel of supported planning actions |
| Reports | Daily/weekly/monthly/quarterly views, saved report dates, explicit generation with owner-bound status polling, authenticated PDF download/share, trade-review detail/dialogue, source chart with bounded polling, evidence/plan facts, stored analysis and explicit refresh, review-bound CFO messages with history, private PNG screenshots, notes/confirmed lessons, completed-week reflections and review links, Spot import and Bybit derivative episode import |
| Admin | AI statistics and FINN overview, system health/telemetry/runtime, paged user search/plan filters/usage and explicitly confirmed plan/quota/status edits, filtered logs and explicit log analysis; fresh owner/admin check plus server authorization |
| Profile | Full trader profile groups and context, timezone, account language/appearance, portfolio allocation editor and Live/Paper cash alerts, existing broker/push/account controls |

Custom Smart DCA uses the backend's canonical five benchmark zones and step
amounts, with monotonic factors between 5% and 300%. Editing without changing the
execution setting preserves existing curves, including older plans. A mobile
plan save does not activate a bot or submit an order. General custom curves use
the existing market-score contract. The server still enforces ownership and
execution controls; client confirmation is an additional review boundary.

The mobile proposal allowlist supports the existing planning/profile/asset and
trade-plan adapters, with explicit confirmation and a freshly checked snapshot.
It does not bypass server execution flags or enable manual Live orders, Live bot
activation or portfolio rebalance through the chat. Existing direct bot controls
retain their risk acknowledgements. No real financial action is part of UI QA.

Exchange reviews use exact imported fill IDs, separate closure and same-account
attestations, and a stable operation key on retry. Bybit reviews preserve the
server episode identity, source/category/position and evidence cursor; the user
attests closure, rather than the app declaring a verified zero position. A PNG
is chosen explicitly, capped at 3 MiB and sent as authenticated raw image bytes;
the copied native cache file is removed even after invalid/aborted selection.

## Validation for this batch

- TypeScript check passed; 106 mobile tests passed.
- Expo lint passed with 0 errors and 80 warnings.
- Web, iOS and Android Expo exports passed. A signed generic iOS Release
  build with Xcode 27.2 and strict codesign verification passed; the temporary
  local signing override excludes push and is not committed.
- Independent synthetic browser QA covered 390px/320px navigation and layout,
  Analyse/Bots, allocation-to-profile navigation, confirmed Paper transfer,
  strategy CRUD, conversation restoration and publish/confirm/execute ordering,
  and the dated PDF endpoint. All API responses were intercepted locally.
- Final DCA-specific browser QA checked five points, benchmark input, step
  interpolation, policy fields and preservation through an edit.
- A mobile-generated DCA payload also passed the actual Python backend
  `is_confirmed_dca_amount_rule` validator without a service/database connection.
- Security re-review accepted the refetched-proposal validation. Architecture
  re-review accepted the owner-bound portfolio history and canonical DCA curve.

Physical iPhone installation/navigation evidence is recorded separately from
synthetic tests. Real exchange attestation writes, admin edits, provider content,
Android native runtime, push delivery and store distribution are not proven by
mocks or bundle exports. No production financial or admin mutations are part of
this validation.

Advanced parity validation adds independent read-only Security/Architecture review,
320px synthetic report/review navigation and explicit Spot import attestation
transport. Native screenshot cache cleanup is covered through the actual picker
service with a mocked platform; protected PNG transport is covered through the
actual API client, including token refresh and size rejection.

Latest local advanced batch: 106/106 mobile tests, TypeScript, Expo lint
(0 errors/80 warnings), all three Expo exports, a signed generic iOS Release
build and strict codesign verification passed. Independent synthetic QA accepted
Spot attestations, raw PNG rejection/upload/download/delete, Bybit exact episode
identity and retry-key reuse after a simulated 503, hidden non-admin navigation
and server-403 clearing. Chart failure backoff matches the server's five-minute
retry window. Architecture and Security reported no remaining scoped blocker.

The advanced build was installed over the existing app on the connected iPhone
17 Pro (iOS 27.2.1). Launch succeeded and the physical screen showed the retained
account session, Live Portfolio valuation and history with glass navigation.
After raising the Device Hub window, remote taps and text input worked. Native
checks observed Analyse with BTC/EUR data/chart, Bots and own details, saved
Plans and Strategies, Profile, report history/daily content and authorized AI
admin data. A harmless CFO test was typed and sent; its reply was observed: the
assistant was reachable and would perform no action. Native screenshot selection
for a real review and real import persistence remain untested. No actual import attestations, admin edits or orders
were executed on the user's account.

The physical check also found low-contrast modal close/profile-initial text and
missing horizontal padding on strategy/admin screens; these were corrected. A
chat ScrollView ref was attached so new messages can actually scroll into view.
Trade-review feed/push destinations retain the validated review identity instead
of opening a generic conversation.

Documentation reality: docs/agents/qa.md still calls mobile automated tests
undefined; mobile/package.json actually defines test:chat. Validation used that
verified existing command, as also documented in the Build entry points.

## Desktop visual structure

The native pages render the existing desktop composition rather than an
independent mobile design. DesktopWorkspaceFrame follows FinnWorkspaceShell's
slate canvas, white framed section, blue eyebrow, heading, active status and
stacked process steps. Copy is selected from trimmed snapshots of the web
nl/en/de dictionaries. BrandMark uses the exact desktop SVG paths and accent.

The native mapping is:

| Desktop source | Native presentation |
| --- | --- |
| FinnWorkspaceShell / WorkspaceSteps | DesktopWorkspaceFrame |
| portfolio/page and AllocationProposal | Goal + nested proposal + allocation, broker table, four metrics, history, bots in desktop order |
| AssetWorkspaceV3 | Active asset, visible watchlist, chart, scores, evidence |
| MyPlanWorkflow | Same plan heading/copy, three steps, advice panel, featured plan, all plans |
| bot/page and BotFocusView | Blue-accent header, filters/list, selected bot details inline |
| profile/page and report/page | Desktop headings; review list precedes report controls |
| AIAssistant dock | Desktop brand, 15px/24px text, pale-blue user messages, full-width assistant answers |
| public/login/page | White form, desktop brand/copy, slate labels, rounded inputs |

Deliberate mobile adaptations retain the previously requested native bottom
tabs and glass entry, the CFO feed only on CFO, and inline cash-alert controls.
Desktop columns stack on narrow screens. Broker tables scroll horizontally.
Unknown valuation renders the same text-only allocation state as desktop;
no empty chart suggests unverified data. These are not pixel-identical pages.

Independent QA accepted the synthetic desktop-to-mobile visual scope on
application commit 5a8f355c1431ede6c035acaf5030ad086d8c2fe2. Portfolio was compared
with the actual local desktop page at 320/390 px; padding, nested proposal,
section order and unknown valuation were checked. The unchanged-route matrix
covered Analyse, Plan, Bots, CFO, Report and Profile; final Login/BrandMark/chat
were checked separately. Long-chat resize/reading position and next-answer
following passed. All fixture traffic was intercepted locally; there were no
production writes. Existing mixed NL/EN report content is a separate content
issue.

Final application validation: TypeScript, 106/106 existing tests, Expo lint
(0 errors/80 warnings), web/iOS/Android exports, signed native Release and strict
codesign all passed. This final build has not yet been installed: CoreDevice
returned error 4016 because the connected iPhone did not grant the required
service/connectivity assertion. An unlock/reconnect request is pending. The
older physical check above must not be treated as acceptance of this build.
No main merge or production deployment was performed.


## All-page follow-through

Application source 328b8f75e0fb24ccd654fe2cdda64ca92f11fd55 adds the
page-specific desktop composition across every native route, rather than
accepting the shared frame as proof of parity. Independent QA accepted the
following synthetic 390/320px matrix; unchanged-route evidence from c9996d370
was retained and the later Admin/palette/refresh differences were re-exported
and checked on exact 328b8f75e.

| Page | Measured scope |
| --- | --- |
| Portfolio | Prior paired desktop comparison, frame/proposal/metrics/history; no regression |
| Analyse | Score band, four asset-wide historical horizons, matrix/year selection, readable dark heatmap |
| Plan | Desktop intro/advice, one empty plans state, plan detail/editor reachable |
| Strategies | Two KPI cards, searchable overview, list/detail/editor and separate creation card |
| Bots | Filters/selected details, All trades pagination 0→50→refresh 0, explicit unknown environments |
| CFO | Feed/conversations/chat reachable, existing native navigation retained |
| Reports | Desktop header, dark CFO review introduction, reviews before report sections |
| Profile | Account/subscription cards and summary before editing; Cancel restores snapshot with zero PATCH; Save emits one synthetic PATCH |
| Admin AI | Dashboard headings, measured KPIs, distributions and named data tables |
| Admin Telemetry | Named metrics/tables; private prompts remain hidden even under Details |
| Admin Users | Structured searchable/filterable user table and guarded editor |
| Admin Logs | Level/source choices, CFO issues, privacy-hidden messages; two synthetic analyses preserve logs/issues |
| Login / chat | Existing desktop-derived rendering retained |

Regular-user testing observed no admin link and zero admin API calls. There
were no page errors or horizontal document overflow in the matrix. Security
review accepted c9996d370 and follow-up 3081d2959/328b8f75e: no new execution,
authentication or owner boundary was introduced. Telemetry generic Details
cannot bypass the prompt privacy gate; raw log.message is not displayed.

Build validation on final application source passed: TypeScript, 106/106
existing tests, Expo lint (0 errors/80 warnings), all three platform exports,
signed native Release, and strict codesign verification. Physical installation
still fails with CoreDevice 4016, so these results do not assert physical iPhone
or Android runtime acceptance or pixel identity. Desktop Bot/Profile/Strategy
comparisons used source structure where the mock desktop session entered
onboarding. A small nonblocking Admin AI heading wrap remains on 320px.

The review gallery contains only synthetic screenshots and is stored outside
the repository. No production API calls/writes, actual account edits, imports,
financial actions, main merges or production deployments were performed.


## Icon-only bottom navigation

The shared glass tab bar now uses one icon family at 28px: wallet (Portfolio),
chart (Analyse), checked clipboard (Plan), robot (Bots), and chat (CFO).
Inactive icons are outlined; the active icon is filled and blue. Visible text
labels are hidden while localized accessibility names and stable tab test IDs
remain. This applies to the shared navigation across all pages.

Independent targeted synthetic QA passed on 320/390px: five named tabs, correct
selected state and page after each tap, visible material-community font glyphs,
no label text or horizontal overflow, and 57×51px touch targets at 320px. The CFO
entry remained reachable. Existing 106 tests, TypeScript, Expo lint (0 errors /
80 warnings), all platform exports, native Release and strict codesign passed.
The updated native build could not be installed: CoreDevice 4016 still blocks
the device connectivity/service assertions. No physical icon check is claimed.

## Real backend follow-up

The subsequent functional batch adds direct guarded order preview/confirmation,
Live preflight, bot reassessment/backtests and both broker settings. It also
corrects Expo's test API host binding. See [REAL_BACKEND_PARITY.md](./REAL_BACKEND_PARITY.md)
for real API/data-persistence evidence, independent acceptance and device limits;
the earlier intercepted-response checks above remain synthetic evidence.
