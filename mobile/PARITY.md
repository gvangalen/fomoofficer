# Mobile trader pages

This preview uses the existing authenticated product APIs. The scope is normal
trader pages; administrator tools are not included. It is not a production or
store release.

| Page | Available in the mobile client |
| --- | --- |
| Portfolio | Live default, Paper option, broker holdings and values, verified allocation chart, value history, bot positions/trades, compact CFO allocation proposal and explicit confirmation, cash alert, confirmed cash target comparison, confirmed transfers between own Paper bots |
| Analyse | Watchlist and catalog search, asset categories, verified crypto market selection, actual stock quote currency, exact-market indicators/weights/scoring rules and removal, source times, day/week/month/quarter history |
| Plan | Saved setup list/details, create/edit, all four score conditions, daily/weekly/monthly DCA calendar or benchmark trigger, links to strategies |
| Strategies | Saved strategy list/details, create/edit/delete, fixed sizing and custom curves, entry/stop/targets, stale-edit checks |
| Bots | Capital/status filters, existing configuration and risk acknowledgement controls, own decision reasons and recent trades, new-bot entry through CFO |
| CFO | Updates only on this page, conversation history/new conversation, global contextual chat, restored pending proposals, explicit review/confirm/cancel of supported planning actions |
| Reports | Daily/weekly/monthly/quarterly views, saved report dates, explicit generation with owner-bound status polling, authenticated PDF download/share, trade-review details, stored analysis, notes and confirmed lessons |
| Profile | Full trader profile groups and context, timezone, account language/appearance, portfolio allocation editor and Live/Paper cash alerts, existing broker/push/account controls |

Custom Smart DCA uses the backend's canonical five benchmark zones and step
amounts, with monotonic factors between 5% and 300%. Editing without changing the
execution setting preserves existing curves, including older plans. A mobile
plan save does not activate a bot or submit an order. General custom curves use
the existing market-score contract. The server still enforces ownership and
execution controls; client confirmation is an additional review boundary.

The mobile proposal allowlist does not enable manual Live orders, Live bot
activation or portfolio rebalance execution. Advanced exchange-review import,
review screenshot upload, dedicated review dialogue and administrator workflows
are not replicated here. These are explicit remaining parity gaps, rather than
buttons that silently redirect to unrelated actions.

## Validation for this batch

- TypeScript check passed; 93 mobile tests passed.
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

A signed generic iOS Release build can be prepared without the phone. Physical
keyboard/scroll/share behavior on this batch, real backend persistence/provider
responses, Android native runtime, push delivery and store distribution are not
proven by mocks or bundle exports. The user took the iPhone away during this
batch; no device access or production mutations were attempted.
