# Compact bot filtering and clearer list

Application source:7ea16f979477c76eb50440e12072fff0eba3b06d.

Live/Paper/All remain directly available and default Live is unchanged. Status selection moves from a second segmented row into a single filter button alongside capital tabs. Its sheet preserves all/active/inactive, selected state is visible in the list summary and button indicator, and visible bot counts reflect both filters. No backend filter or execution logic changed.

Each bot has a separate standard neutral bordered surface, full-width name/market identity above status/actions and a selected outline matching the inline detail. Options have explicit labels and44px targets. Existing editor, delete, order, activation, capital and trade contracts remain unchanged.

Build checks: TypeScript pass; lint zero errors and79 existing warnings; explicit local API18001 web export pass; signed iOS Release and strict codesign verification pass. Installed/launched on physical iPhone, native JS SHA256:71e84b501f20fd24d34bbb4db90bc7df3e641a354d040d080eb8e2faefe816c2. Native filter interaction not separately observed for this source. No main merge/deploy or business action.

Independent targeted QA: ACCEPTED at320/390px. Browser-only synthetic GET bot/configs represented four Live/Paper x active/inactive combinations. All nine capital/status selections returned the expected bots/counts on both widths; default Live/all retained. Status sheet open/dismiss/reopen/reselect preserved the selected filter. Empty configurations showed zero bots with usable filters. Long names wrapped, document width equalled viewport, selected border matched current bot and options opened/closed without editing. Only local GET and disposable auth-login POST were allowed; automatic allocation/analytics blocked. No bot/order/activation/settingswrites. Screenshots remain local under /tmp/mobileqa-bot-plain-{320,390}.png, /tmp/mobileqa-bot-actions-390.png and /tmp/mobileqa-bot-empty-320.png. Build separately inspected plain320 screenshot. Synthetic configs establish UI filtering behavior, not real broker data or native device interaction.
