# Fomo Officer / CFO migration inventory

Status: in progress, 8 December 2026. This is a migration inventory, not a live release verdict.

## Target and compatibility boundary

- Public product: Fomo Officer, assistant: CFO, canonical web origin: `https://fomoofficer.com`.
- `tradamind.com` must keep serving existing web sessions and older mobile builds through the cutover. Cookies cannot move between these two registrable domains; users will sign in again on the new origin.
- Preserve existing `finn_*` Python/database identifiers, API payload keys, migrations, stored client keys, mobile `X-Tradamind-Client` header, and native bundle IDs until there is an explicit versioned migration. These are compatibility contracts rather than display names.
- `Tradamind BV` is the currently recorded legal company name. Product branding does not establish a legal-entity name change.

## Release order and measured gates

1. Finish independent QA of the currently open FINN Paper bot-cash repair (#1595) on its own SHA. Do not mix that code into the rebrand branch without its release verdict.
2. Verify `fomoofficer.com` registration and delegation, point the intended web host to the production edge, and issue a valid TLS certificate. On 8 December MijnDomein showed `Domein is actief`, but the authoritative `.com` parent still returned `NXDOMAIN` and Verisign RDAP returned HTTP 404. The MijnDomein zone itself exists with default A/AAAA records; public resolvers cannot reach it. Ticket #2356678 is with a human registrar specialist. Do not edit A/AAAA records or attempt HTTP-01 issuance until the parent publishes the delegation. Keep old-domain TLS and routes active.
   A temporary `fomoofficer-bootstrap.conf.example` serves only HTTP-01 challenges and otherwise redirects to the old HTTPS origin. Once the registry publishes NS records, replace the apex and `www` A records with the Oracle IPv4 address `134.98.150.125` and remove the default apex/wildcard AAAA records because this host has no public IPv6 address. Preserve mail records. Then use Certbot's webroot authenticator with `/var/www/letsencrypt` for both names, install the final HTTPS host, and verify `nginx -t` and both origins before making the new origin canonical.
3. Release dual-domain backend auth, origin/CSRF, canonical reset-link and frontend API routing, then test login, refresh, logout, reset and owner isolation on each origin. The public reset route chooses `https://fomoofficer.com` or `https://tradamind.com` from an exact, allowlisted request host; arbitrary Host headers cannot set the mail destination. `PASSWORD_RESET_BASE_URL` remains the explicit fallback for non-public hosts and background callers. Inspect an actual reset email before announcing the new origin. The backend currently loads `.env` with override enabled. On 8 December the production `.env`/PM2 snapshot exposed `FRONTEND_URL=https://staging.tradamind.com`, no `PASSWORD_RESET_BASE_URL`, and no `EMAIL_HOST`/`EMAIL_USERNAME` in those locations. Locate the effective mail credential source before changing or claiming reset delivery. Keep the existing mobile header and old API URL working.
   MijnDomein lists an active e-mail package for `fomoofficer.com`, but its management page says `Jouw product wordt momenteel klaargezet`. Its authoritative zone has no MX answer yet. Do not configure `EMAIL_USERNAME` or sender identity for a mailbox that is not provisioned; after provisioning, verify MX, SPF/DKIM, SMTP authentication and an actual received reset message. The application currently uses `EMAIL_USERNAME` as both SMTP login and From address.
   The protected workflow can select the new origin for `auth_preflight` only. Other profiles still contain old-origin reads and must not be reported as new-domain acceptance.
4. Release display branding on web, mobile and generated frontend export. Validate NL/EN/DE text, install manifest, mail and reports. Replace old artwork only after an approved new asset exists.
5. Update GitHub Actions repository guards and environment values before renaming the GitHub repository. Keep `/home/ubuntu/antigravity-trading-tool` as the stable server checkout path during the first domain release; deploy, rollback, PM2, QA and fixture operations all reference it. Move that path only in a separate atomic release that updates and tests every caller. Set `EXTERNAL_BASE_URL=https://fomoofficer.com` for the new-domain smoke; the current deploy default probes the old origin. Verify CI, Auto Deploy and protected QA on the final repository name and SHA. The protected report records `base_url` so an old-origin run cannot be mistaken for new-origin evidence.
6. Move the local project folder only after linked worktrees and the dirty original checkout have a safe `git worktree repair` or standalone-clone migration. Never move or delete the dirty checkout as cleanup.

## Open GitHub branches and pull requests

At inventory time the repository was `gvangalen/antigravity-trading-tool`, with eight open PRs and no open issues. Classify them by current main and release status before closing or rebasing:

| PR | Subject | Disposition to verify |
| --- | --- | --- |
| #1595 | Paper bot-cash completion | Active repair; preserve and finish QA separately. |
| #1512 | Retained plan-review QA evidence | Determine whether its exact-run evidence is still needed. |
| #1477 | Personal plan/bot evidence | Compare with current shared-context release. |
| #1408 | Ledger BTC watch-only portfolio | Dependent on #1407; review product need and branch dependency. |
| #1407 | One-off Paper order/owner reserve | Review execution boundary and release status. |
| #1326 | Selected feed evidence QA | Compare with current merged feed journey. |
| #1234 | AAPL release evidence | Check whether protected release evidence is archived elsewhere. |
| #1193 | Smart DCA exact-pair guidance | Compare with current Smart DCA behavior and tests. |

## Cleanup classification

- **Completed in the rebrand branch:** npm package identities are `fomoofficer-web` and `fomoofficer-mobile`, with matching lockfiles. The old web/backend READMEs that described separate repositories, Vercel and SQLite were replaced with the verified monorepo entry points. Package identity changes do not rename a directory or native app ID.
- **Retain:** tracked `frontend/out` is a required generated deployment artifact; rebuild it from source after visual changes. Historical migrations, `finn_*` storage schemas and old mobile protocol identifiers remain active compatibility data.
- **Candidate only:** several `frontend/public/tradamind*` and generic logo files have no direct source reference in the current frontend, but may still be requested by installed PWAs, native packages or external pages. Do not remove them based on source grep alone; use access logs and the shipped manifest first. `icon-192x192.png` still has source references.
- **Candidate only:** files containing `legacy`, `deprecated`, `TODO` or `FIXME` are not dead-code evidence. Removal requires route/import/task reachability plus behavior tests.
- **Known operational debt:** the original working tree is far behind main and contains local changes; the new isolated worktree must not be used to overwrite it.

## Directory rename dependencies

The product-facing names can change without moving these three paths. Moving them requires one atomic CI/deploy/QA transition:

| Current path | Required callers before a physical move |
| --- | --- |
| `frontend/trading-tool-frontend` | CI working directories/cache paths/export check, deploy and rollback paths, protected QA, frontend scripts and documented local commands. |
| `backend/trading-tool-backend` | `PYTHONPATH`, pytest config, CI/provider scripts, deploy and rollback, Celery/PM2 startup and protected QA control-plane paths. |
| `/home/ubuntu/antigravity-trading-tool` | GitHub deploy/QA workflow remote directory, server checkout, rollback markers, PM2 and operational scripts. Keep stable for first domain release. |

The original local checkout at `/Users/gvangalen/Documents/antigravity-trading-tool` has uncommitted changes and many linked worktrees. A filesystem rename before repairing those Git worktree pointers would strand the checkouts. The rebrand worktree is isolated; the original checkout remains untouched.

## Remaining acceptance gaps

- `.com` registry delegation, DNS, certificate and HTTPS response for `fomoofficer.com`; the existing old-origin HTTPS response remains active.
- The Oracle host has `/etc/nginx/sites-available/fomoofficer` staged from the repository example (SHA-256 `b50d29cda0bf535b1afd12e6a78e930ec338a3c101eb235780902078a29eda95`) but it is deliberately not in `sites-enabled` until the domain is delegated and the matching certificate exists. The existing Nginx configuration still passes `nginx -t`.
- The temporary HTTP bootstrap host is enabled on the same Oracle server from `fomoofficer-bootstrap.conf.example` (SHA-256 `84581d3c9e5ab4d628ffeaf7e67bc4013d2bd7c12a5252e56936dc5240a63fb8`). A direct `--resolve` probe returned the ACME challenge file, while ordinary HTTP redirects to the existing `tradamind.com` HTTPS site. The probe file was removed. Nginx remains active, `nginx -t` passes, and the old `/api/health` returns HTTP 200. This is only server preparation; public DNS still has no `.com` delegation.
- Real dual-domain auth and reset-flow QA; old and new browser sessions are distinct.
- Native installed-app identity and push subscription migration; changing bundle IDs creates a separate app.
- Public-facing report/PDF/email/push copy and artwork review for all locales.
- GitHub repo rename and local folder migration after release and worktree safety checks.
- Active runtime and dependency evidence for each proposed code deletion.
