# Fomo Officer / CFO migration inventory

Status: public domain and active project-path cutover live; old-origin category measurement active on 9 December 2026. This is a migration inventory, not a complete CFO product acceptance verdict.

## Target and compatibility boundary

- Public product: Fomo Officer, assistant: CFO, canonical web origin: `https://fomoofficer.com`.
- `tradamind.com` remains registered through the cutover for old links and older mobile API clients. Cookies cannot move between these two registrable domains; users sign in again on the new origin.
- The old web origin now returns a temporary redirect to the same path on `fomoofficer.com`. Its `/api/` endpoint stays on the backend for older clients. Keep the old registration and certificate until legacy API use is retired and renewal/links have been audited.
- The manual `Legacy Origin Log Audit` workflow samples up to seven days of a dedicated HTTPS Nginx log for `tradamind.com` and prints aggregate request counts without addresses, paths, or query strings. Shared/inherited logs return `no_isolated_legacy_log`; an empty or too-new log is inconclusive, not proof of zero old-client use. Even a sampled zero count is not a complete mobile/PWA retirement decision.
- The 9 December read-only audit first found one exact old apex/`www` HTTPS vhost with an API location and no own access log (`no_isolated_legacy_log`). The separate [category-log dry run](https://github.com/gvangalen/fomoofficer/actions/runs/48242505707) returned `ready_for_apply`; [apply](https://github.com/gvangalen/fomoofficer/actions/runs/48242588095) returned `applied` on exact live SHA `fe205677854059d46fe9878149dcfdf24caefed0`. Nginx reload and both exact HTTP 200 healthchecks passed; the old web origin still redirects. The log writes only timestamp and `api`/`health`/`web` category, with no address, hostname, request path, query or cookie.
- The first [post-install aggregate audit](https://github.com/gvangalen/fomoofficer/actions/runs/48242679606) returned `short_observation`: 5 old-origin API requests other than health, 1 health request and 1 web request on 9 December. This is a short window and does not identify a client or prove sustained traffic. It does establish that the old API received non-health requests immediately after logging began. Keep the old API and domain active; repeat the bounded audit after an adequate observation window and inspect installed-app compatibility before retirement.
- Preserve existing `finn_*` Python/database identifiers, API payload keys, migrations, stored client keys, mobile `X-Tradamind-Client` header, and native bundle IDs until there is an explicit versioned migration. These are compatibility contracts rather than display names.
- `Tradamind BV` is the currently recorded legal company name. Product branding does not establish a legal-entity name change.

## Release order and measured gates

1. Keep the FINN Paper bot-cash repair (#1595) separate from the rebrand. It retains its own independent QA verdict and release SHA.
2. The domain and edge gate completed on 8 December: the `.com` parent delegates to Mijndomein, both apex and `www` A records resolve to the Oracle IPv4 address `134.98.150.125`, and the default apex/wildcard AAAA records were removed because this host has no public IPv6 address. The MX, SPF, DKIM and DMARC records were preserved. Certbot issued a certificate for both names with webroot `/var/www/letsencrypt`, expiring 8 March 2027. The final HTTPS virtual host is enabled; `nginx -t`, `https://fomoofficer.com/`, its `/api/health`, and the old-origin `/api/health` passed. DNS and HTTPS availability do not by themselves prove the new-domain login.
3. Dual-domain backend auth, origin/CSRF, canonical reset-link and frontend API routing are live on SHA `d2bcb3af17f014d0d3aef8341c0a5fc9ff471c17`. The public reset route chooses `https://fomoofficer.com` or `https://tradamind.com` from an exact, allowlisted request host; arbitrary Host headers cannot set the mail destination. `PASSWORD_RESET_BASE_URL` is the explicit fallback for non-public hosts and background callers. The production environment now sets both it and `FRONTEND_URL` to the new origin.
   MijnDomein has an active `noreply@fomoofficer.com` mailbox. SMTP STARTTLS and IMAP authentication passed on 8 December. A real password reset message arrived with Fomo Officer subject and an HTTPS link to the new domain; token validation, password reset, new-password login and single-use rejection passed. Temporary application test accounts were deactivated. The user's existing account successfully opened its data on the new origin. The old API still returned HTTP 200 after the web redirect.
   The protected workflow can select the new origin for `auth_preflight` only. Other profiles still contain old-origin reads and must not be reported as new-domain acceptance.
4. Release display branding on web, mobile and generated frontend export. Validate NL/EN/DE text, install manifest, mail and reports. Replace old artwork only after an approved new asset exists.
5. The GitHub repository is now `gvangalen/fomoofficer`. The first renamed-repository release is live on SHA `c4ee186232d96086581ee4a455ee3a85368c2c15`; CI, Auto Deploy, backend health, frontend build-info, old web redirect, old API compatibility, and the new report-print route were checked on 8 December. The production deploy default `EXTERNAL_BASE_URL` and effective `REPORT_PRINT_BASE_URL` are `https://fomoofficer.com`. The protected report records `base_url` so an old-origin run cannot be mistaken for new-origin evidence.
6. A separate clean local clone exists at `/Users/gvangalen/Documents/fomoofficer`. The dirty original checkout and its linked worktrees remain untouched. The internal path release merged as #1598 and deployed on SHA `b8243d7c6aa3f95503280a3835bb648d9395f50d`. On the active Oracle host `134.98.150.125`, all ten production PM2 processes run from `/home/ubuntu/fomoofficer` and the renamed web/backend subpaths. Backend health and frontend build-info both returned HTTP 200 with that SHA; the old web redirect, old API and a frontend chunk from a pre-cutover tab still worked. The previous checkout at `/home/ubuntu/antigravity-trading-tool` remains untouched as a rollback source. Do not treat the obsolete Oracle address in the old local deploy helper as the production host.

## Open GitHub branches and pull requests

On 8 December, the renamed repository had eight open PRs. Two were closed after comparison with current `main`; six remain open and must be reviewed on their own merits before rebasing or merging:

| PR | Subject | Disposition to verify |
| --- | --- | --- |
| #1595 | Paper bot-cash completion | Open: active repair, with a separate live verdict still needed. |
| #1512 | Retained plan-review QA evidence | Open: exact-run fixture recovery; preserve until the protected child is resolved. |
| #1477 | Personal plan/bot evidence | Open: unmerged product changes; compare with the current shared-context behavior before any rebase. |
| #1408 | Ledger BTC watch-only portfolio | Open: depends on #1407 and a provider pilot; feature remains off. |
| #1407 | One-off Paper order/owner reserve | Open: distinct financial-state work; requires its own safety and release review. |
| #1326 | Selected feed evidence QA | Closed: the current journey requires actual `read_linked_strategies` evidence and has passed on that contract; this older alternative is obsolete. |
| #1234 | AAPL release evidence | Closed: `git cherry main` found its documentation patch already represented in `main`. |
| #1193 | Smart DCA exact-pair guidance | Open: distinct unmerged guidance flow; retain for product review. |

## Cleanup classification

- **Completed in the rebrand branch:** npm package identities are `fomoofficer-web` and `fomoofficer-mobile`, with matching lockfiles. The old web/backend READMEs that described separate repositories, Vercel and SQLite were replaced with the verified monorepo entry points. Package identity changes do not rename a directory or native app ID.
- **Retain:** tracked `frontend/out` is a required generated deployment artifact; rebuild it from source after visual changes. Historical migrations, `finn_*` storage schemas and old mobile protocol identifiers remain active compatibility data.
- **Candidate only:** several `frontend/public/tradamind*` and generic logo files have no direct source reference in the current frontend, but may still be requested by installed PWAs, native packages or external pages. Do not remove them based on source grep alone; use access logs and the shipped manifest first. `icon-192x192.png` still has source references.
- **Candidate only:** files containing `legacy`, `deprecated`, `TODO` or `FIXME` are not dead-code evidence. Removal requires route/import/task reachability plus behavior tests.
- **Known operational debt:** the original working tree is far behind main and contains local changes; the new isolated worktree must not be used to overwrite it. Historical `TRADAMIND_*` environment variables and compatibility endpoint names remain until their consumers are migrated.

## Directory rename dependencies

These three path changes are live on SHA `b8243d7c`; the old checkout remains available for rollback:

| Padwijziging | Aangepaste koppelingen |
| --- | --- |
| `frontend/trading-tool-frontend` → `frontend/fomoofficer-web` | CI working directories/cache paths/export check, deploy and rollback paths, protected QA, frontend scripts and documented local commands. |
| `backend/trading-tool-backend` → `backend/fomoofficer-backend` | `PYTHONPATH`, pytest config, CI/provider scripts, deploy and rollback, Celery/PM2 startup and protected QA control-plane paths. |
| `/home/ubuntu/antigravity-trading-tool` → `/home/ubuntu/fomoofficer` | GitHub deploy/QA workflow remote directory, server checkout, rollback markers, PM2 and operational scripts. The old checkout is retained until rollback compatibility and new runtime are verified. |

The original local checkout at `/Users/gvangalen/Documents/antigravity-trading-tool` has uncommitted changes and many linked worktrees. A filesystem rename before repairing those Git worktree pointers would strand the checkouts. The rebrand worktree is isolated; the original checkout remains untouched.

## Remaining acceptance gaps

- Domain delegation, DNS, certificate and HTTPS are complete. The Oracle host has `/etc/nginx/sites-available/fomoofficer` enabled; the old web origin redirects to the new site while its API remains active.
- New-domain login, refresh/logout, and a received password-reset email were exercised. An independent owner-isolation and full dual-domain mobile/browser matrix remains open.
- Native installed-app identity and push subscription migration; changing bundle IDs creates a separate app. The VAPID contact address now uses the active Fomo Officer mailbox, while existing subscription keys stay unchanged.
- The capacity harness and owner-canary examples are being moved to the canonical production origin. This does not authorize a capacity run; the existing fixture, latency and operator gates still apply.
- Public-facing report/PDF/email/push copy and artwork review for all locales.
- The internal folders and active Oracle checkout are migrated. The old checkout and dirty original local worktree should be retained until their consumers and any uncommitted changes are inventoried; no blanket deletion is authorized by this release.
- Active runtime and dependency evidence for each proposed code deletion.
