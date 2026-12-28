# Four mobile page structure improvements

Application source:e0b3252e55e6994a484f094fdb8cae6a335aad81.

- Portfolio: existing owner/environment-gated capital overview precedes allocation goals and broker holdings. Its settings entrance carries the actual Live/Paper environment.
- Analyse: the full watchlist remains in the existing market picker; selected-market price, chart and scores no longer follow a duplicated inline watchlist. Page-owned category selection is retained.
- Bots: cards start collapsed. The selected bot's existing keyed detail component expands immediately inside its own group; duplicate identity and outer20px inset are removed. Only one selected detail is mounted, with existing ManualOrderPanel pending-order recovery and action controls unchanged.
- Settings: compact trading, connections, app, account and subscription groups replace inline profile/allocation editors. Trader and portfolio forms open in sheets without an extra card frame. Saving notifies the parent synchronously before/after the existing PATCH; a ref guards dismissal, environment switching and incoming settings navigation while saving. Account/environment keys remain.

Build checks: TypeScript pass; lint zero errors and79 existing warnings;115 mobile tests pass; explicit local API18001 web export pass. Signed iOS Release, strict codesign verification and physical iPhone install/launch pass. Native JS SHA256:3c93c1441b25507c8a43113cc229d98d1be3adbf6e1c527519bf2b73cbd7ecc4.

Independent Security and Architecture found no scoped source blockers. Existing order/pending recovery, owner boundaries and backend API guards are preserved. No new backend/execution permissions or contract change. No main merge or production deployment. Native sheet scrolling/keyboard and expanded-card swiping are not separately observed on this source; installation alone is not native interaction acceptance.

Independent local UI QA: scoped ACCEPTED at320/390px. Capital overview precedes allocation goals; Paper settings entrance opens the Paper sheet. Analyse has no inline watchlist and the market picker retains Aandelen after synthetic AAPL selection with a1.6second delayed actual local workspace GET. Synthetic bot GET configs show zero initial details, one chosen bot's detail inside its own group, clean collapse and identity-correct switching without duplicate headers or document overflow. Settings groups and trader/portfolio editor open/cancel/reopen pass on both widths. Intercepted preference PATCH stayed pending with close/environment disabled, then simulated500 and200 produced error/success feedback and unlocked controls. No actual preference PATCH, orders, activation, model messages or production access; all nonGET except disposable local auth-login were blocked. Existing TradingView unsupported-web-platform feedback remains a web-export limitation.

Screenshots remain local under /tmp/mobileqa-ux4-portfolio-320.png, /tmp/mobileqa-ux4-analysis-picker-320.png, /tmp/mobileqa-ux4-bots-open-320.png (390 equivalents available) and /tmp/mobileqa-ux4-settings-paper-390.png. Build separately inspected bot/settings images. Synthetic watchlist/bot states and browser-simulated PATCH results establish UI behavior, not broker/provider correctness or native device timing.

## Portfolio explanation follow-up

Application source:69501085983db4c0422ba6eb7f6f899e23d6e9b6. The existing localized introductory sentence now opens under a44px info control next to Portfolio, initially collapsed. Retrieval status, errors, valuation warnings and Live/Paper context stay visible. No data/action change. TypeScript, lint(0errors/79warnings), explicit local web export, signed iOS Release/codesign and physical install/launch pass. Native JS SHA256:9fa5c7cb35d95bbaaf64cd42b1eddc4743e3803505d0fd0c921df35947afc2bc. No new tests for this explanation-only move; earlier115-test result retains its e0 source scope. Native info interaction not separately observed.

Independent targeted QA ACCEPTED this follow-up at320/390px: exactly one info control, introductory text toggles0/1/0, both environment choices remain reachable and document width equals viewport. Capital overview top is264px closed/324px open at320,204px closed/264px open at390; closed state saves60px relative to open. This is not an absolute comparison to e0 because header wrapping changed. All businessPOSTs blocked, only local login allowed; no businesswrites. Screenshots remain local /tmp/mobileqa-portfolio-help-{closed,open}-{320,390}.png. Native interaction remains unverified.

The picker-only Analyse layout described for e0 above was subsequently superseded at user request:0de91681c restores the inline watchlist with category retention. See [restoration checks](analysis-watchlist-filter-2026-12-20.md).

## Portfolio metadata deduplication

Application source:eb571932340603017fd4e76d539c0b030f4c23dd. The successful retrieval banner and duplicate broker line above the capital overview are removed. Retrieval time remains in the capital card and broker identity in the broker-holdings card. Loading/refreshing feedback remains conditional, and existing load-error, valuation and Paper-context messages are unchanged. No data/action change.

TypeScript, lint(0errors/79warnings), explicit local web export, signed iOS Release/codesign and physical install/launch pass. Native JS SHA256:e6402474597f7a22e4e2585ecdb8ffd9784ce293bbd05263ecde535c2794318e. Native metadata display is not separately observed for this source. No main merge/deploy or user-initiated business action.

Independent targeted QA: scoped PASS/no blocker. At320/390px with browser-only synthetic GET metadata, idle state has no duplicate retrieval/broker line above capital; retrieval time remains in capital and broker identity appears once on its own card, without document overflow. At320px a1.5second delayed summary GET shows loading then removes it; a503 leaves the explicit red load-error message. Screenshots remain local /tmp/mobileqa-portfolio-metadata-{320-idle,320-pending,320-error,390-idle}.png. The local backend then rate-limited repeated disposable logins;390px delay/error were not remeasured, no limit bypass attempted. NonGET business calls blocked; local login only. Native runtime and actual broker metadata correctness are outside this check.
