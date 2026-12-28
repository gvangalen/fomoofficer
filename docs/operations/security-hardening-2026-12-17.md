# Security remediation — 17 December 2026

Scope: the user's security review of production revision
`13756b6c9b8aa30c61f598d249f5ff82e51778b1`. This work does not enable Live
trading. Canonical candidate and acceptance state are in
`docs/agents/FINN_RELEASE_STATUS.md`.

## Controls and verification boundaries

| Finding | Repair | Measured evidence / remaining deployment step |
| --- | --- | --- |
| Webpush SSRF | Exact HTTPS push-provider hosts at subscribe and send; reject private, reserved, mapped and transition addresses; resolve once and connect to a pinned numeric socket with original-host TLS/SNI verification; no redirects/proxy environment | Targeted URL/DNS/transport regressions. A separate UID-bound IPv4/IPv6 packet-filter guard blocks private TCP/443 while preserving DB/Redis ports. Guard tested in an isolated Linux network namespace; **not installed on production**. |
| Access JWT remains usable after logout | Login/refresh issue signed session ID; every ordinary API request validates same-owner active/unexpired/unrotated refresh session and active verified user; access-cookie/Bearer logout also revokes that session | Session lifecycle, sibling/cross-owner and access-only logout tests. Existing access tokens without `sid` must refresh or sign in again after rollout. Already accepted or queued work is not cancelled. |
| Unlimited SSE connections | Redis-atomic 2 streams/owner, 120-second transport deadline, 135-second expiring leases, 1-second polling, repeated authentication, bounded reads and finally-release | Separate-process real Redis test admitted two and rejected two with HTTP 429; different owner unaffected and released slot reusable. Client catches SSE closure and continues polling. Strict real polling/SSE parity caught and repaired a Pydantic datetime representation difference. |
| CSRF/CORS defect found during review | Cookie presence always requires CSRF even with a dummy Bearer header; security checks use raw ASGI path; production removes plain-HTTP loopback/development-port/IP CORS defaults and ignores legacy regex overrides | Actual middleware regressions. Exact `https://localhost` is retained for existing Capacitor Android virtual-host configuration, plus Capacitor/Ionic native schemes; this remains a documented device-test boundary, especially on developer devices with a trusted local CA. |
| Provider application storage | All inspected Responses paths explicitly use `store=False`; no prior response cursor; bounded verified local context and current-turn tool exchange are replayed | Stateful-cursor test contracts migrated without removing fact-preservation checks. Encrypted reasoning is held only inside that bounded turn and is not included in the persisted tool trace. Genuine worker/provider validation is recorded in canonical status. |
| Missing web headers | Shared Nginx HTTPS policy with HSTS, CSP, DENY framing, nosniff, referrer and permissions policy; upstream duplicate headers hidden | Real isolated Nginx returns all six headers on HTTP 200 and 404. Chromium loads the actual TradingView module and iframe with no CSP violations or failed requests. Installation preview/apply helper validates config and rolls back on failure. **Production Nginx has not been changed.** |
| Dependencies | Hashed universal backend lock, patched FastAPI/Starlette/Pydantic with schema compatibility migration; patched Next and selected build dependencies; compatible Metro patch instead of incompatible image-size override | Backend lock audit and web production/full audit measured separately. Mobile web/iOS/Android exports are bundle checks, not native device/store validation. Remaining mobile advisories must be classified by actual dependency path, not presented as proven app exploits. |

## Provider data inventory

| Category | Sent to provider | Application storage and scope |
| --- | --- | --- |
| Current user message | The current question, including anything the user chooses to type | Owner-scoped local chat; default text retention 30 days, configurable by `FINN_V2_MESSAGE_RETENTION_DAYS` |
| Previous conversation | Bounded, verified local answer/evidence context; no remote conversation cursor | Local owner-scoped state; existing local retention applies |
| Profile | Typed normalized fields only when selected by the tool path; optional `trader_context`/`portfolio_goal` prose capped at 500 characters in tool projection, recognizable email addresses and URLs omitted | Original user preferences are not rewritten; explicit profile edits/withdrawal remain local product controls |
| Selected tool evidence | Typed owner-scoped trading facts needed for selected reads/proposals; obvious contact/credential fields omitted from provider projection | Local tool/audit evidence; default trace retention 90 days, configurable by `FINN_V2_TRACE_RETENTION_DAYS` |
| Reasoning/tool continuation | Current-turn function calls/outputs and opaque encrypted reasoning necessary for stateless continuation | In-memory bounded turn only; not a new local reasoning-history store |
| Credentials | No broker credentials, password hashes, access/refresh tokens or API secret fields are deliberately included in tool projection | Server-side secret stores remain separate |

The projection is **not universal anonymization**: user messages and trading
facts can themselves be personal. `store=False` disables requested Responses
application-state storage; it is **not proof of Zero Data Retention**. OpenAI's
documented default abuse-monitoring retention is up to 30 days, with distinct
MAM/ZDR project controls. Current production configuration does not expose an
admin credential or explicit project setting that can establish the effective
account-level policy. The project owner must verify the exact production-key
project, its data controls and any earlier stored responses before privacy
signoff. No claim is made that historical provider copies were deleted.
Reference checked 17 December 2026:
[OpenAI data controls](https://developers.openai.com/api/docs/guides/your-data).

## Operational rollout (review before applying)

1. Review app-private HTTPS dependencies and find the actual application UID.
   The egress guard intentionally changes only TCP/443 and only that UID.
2. Preview: `python3 ops/deploy/webpush_egress_guard.py --uid <uid>`.
   Install the reviewed helper into a **root-owned** path before using it from
   privileged automation. Apply with `--apply`; rollback with `--remove`.
   The guard is not automatically persisted across reboot; include it in the
   host's approved firewall lifecycle after validation. Do not execute a
   user-writable repository file from a root-owned scheduled unit.
3. Preview Nginx includes using
   `python3 ops/deploy/install_web_security_headers.py <reviewed-site-files>`.
   Apply the reviewed changes with root and `--apply`. The helper installs the
   snippet, runs `nginx -t`, reloads, and restores prior files on failure.
   Locations that define their own `add_header` must retain the shared policy;
   verify public HTML and error responses after installation.
4. Install the hashed backend `requirements.txt`; the input is
   `requirements.in`. Regenerate intentionally with `uv pip compile --universal
   --python-version 3.11 --generate-hashes`. The locked dependency set
   requires a prepared Python ≥3.11 runtime: the measured production Python
   3.10 cannot install the patched DNS dependency. The deployment helper checks
   this before checkout, creates an environment-/lock-hash-specific isolated
   venv and uses it for API, Celery, beat and migrations. It never upgrades the
   existing global runtime. Preserve old runtimes for rollback. Use Node 22+ for
   mobile/Capacitor build tools.
5. Deploy one reviewed SHA, compare backend/frontend/main identity and health,
   then run independent exact-SHA QA. Do not enable broker orders or expand
   Live trading based solely on local tests.

Native device behavior, effective project-level OpenAI controls and actual
production firewall/header installation remain distinct checks; none is
inferred from source or a local bundle export.

## Measured candidate evidence

- Backend universal hash lock: zero known advisories in the final lock audit.
  Clean Linux/Python 3.11 image installs FastAPI 0.138.0, Starlette 1.7.0,
  Pydantic 2.13.4, dnspython 2.9.2, pip 26.3.1 and setuptools 84.2.1.
  All 52 changed backend Python/requirements files match that image byte for byte.
  Actual production-mode preflights reject HTTP localhost/development origins
  even when the previous broad CORS regex override is present.
- Web full dependency audit, including development packages: zero advisories.
  Typecheck, translation lint, 61 translation tests, 151 command tests and
  13 proposal tests, 22 setup tests and static production build pass.
- Mobile full audit: 19 moderate advisories, zero high and zero critical.
  The remaining leaf findings concern legacy glob 7 build tooling and uuid
  through xcode. Xcode's inspected use is uuid.v4, whereas the reported uuid
  buffer-write issue concerns other UUID variants. This is path triage, not a
  claim that all mobile tooling is vulnerability-free. Compatible Expo/Metro
  updates preserve export behavior. Typecheck, lint (0 errors, 87 existing
  warnings), 32 chat tests, and web/iOS/Android bundle exports pass.
- Isolated two-account security matrix and adjacent suites: 236 passed.
  Real Redis with separate processes enforces 200/200/429/429 admission,
  owner isolation and slot reuse. Real Linux packet-filter tests block private
  IPv4/IPv6 HTTPS while DB/Redis ports remain accessible. Independent review
  accepted transactional firewall rollback and the isolated runtime lifecycle.
- Genuine nonsealed worker/provider matrix: 38/38 probes, 16/16 action
  contracts and 9/9 lineage checks pass after repairing strict polling/SSE
  datetime parity. Full action matrix: 18/18 pass. No Live bots or unauthorized
  executions were created. Initial failing evidence is retained, not replaced.
  A fresh synthetic stateless response is not reusable; provider retrieval
  returns 404. These use development credentials and synthetic local accounts.
- Full Git-history scan: gitleaks 8.30.1 processed 5,381 nonempty commits across
  all refs (1.32 GB); 13 redacted generic-key findings independently triaged
  as 11 intentional test/CI fixtures and 2 timezone-code false positives.
  No production/provider credential was identified by this scan. This does not
  establish universal production credential separation.

Private local JSON evidence lives in the ignored `.local-finn-parity-artifacts/`
directory; canonical status records digests. Raw scan reports and environment
values are not committed. CI results must be attached to the candidate PR.

## Initial production prerequisites

Read-only inventory found Python 3.10, no Python 3.11/3.12 executable, application
UID 1001, missing public web headers and a legacy broad CORS regex override.
The code deliberately ignores that override in production/staging; explicitly
configured HTTPS origins remain operator-trusted and must be reviewed. VAPID
keys are not configured, so actual push delivery is a separate configuration
check. No production configuration had changed at that initial review; the later
authorized preparation is recorded below.

Provision trusted Python >=3.11 with venv support before deployment and set
`BACKEND_BASE_PYTHON_BIN` when it is not named `python3.11`. Remove conflicting
legacy global Python/Celery overrides. The precheck runs before checkout;
rollback requires the retained complete target venv, or restores the previous
legacy runtime when rolling back before this helper existed. Do not repair a
running environment with global pip upgrades.

Header installation, UID egress guard, actual OpenAI project controls, physical
native testing and independent authenticated exact-SHA live QA remain explicit
release boundaries. This batch is not approval to expand Live trading.

## Authorized production preparation (17 December 2026)

The user explicitly authorized Python provisioning, the remaining operational
security controls and deployment. The existing OS Python 3.10 and legacy
application runtime are retained for rollback. Python **3.11.18** was built from
[the official security release](https://www.python.org/downloads/release/python-31118/)
under `/opt/fomo-python/3.11.18`; source SHA-256:
`9120e0a653868f6e3698d36cdd99e5a58903ec9469e448f21d98f7b16d8fa290`.
The root-owned `/usr/local/bin/python3.11` launcher executes that absolute
interpreter. A simple symlink caused Ubuntu's venv lookup to select system
`lib-dynload`; the absolute launcher avoids that mismatch. Isolated venv,
SSL, subprocess, sqlite, compression and ctypes imports pass. The candidate
hash-specific production venv is preinstalled with `--require-hashes` and
`pip check` reports no conflicts; the running legacy environment is unchanged.

Reviewed edge helpers and the shared snippet are installed root-owned under
`/usr/local/lib/fomo-security`. Explicit TLS sites `fomoofficer` and `tradamind`
were backed up under `/var/backups/fomo-security-20261217`, previewed, tested
with `nginx -t` and reloaded. Public `/`, `/login`, `/register` and a genuine
404 on **both** domains return all six headers. The IPv4/IPv6 UID-1001 guard is
active and is persisted by root-owned `fomo-webpush-egress.service`, after UFW
and before PM2. From UID 1001, localhost/private HTTPS is refused while TCP
5432, 6379, 8000 connect and public HTTPS health returns 200. No global firewall
chains were replaced. Roll back this guard with `systemctl disable --now
fomo-webpush-egress.service`; restore the backed-up Nginx sites and validate
before reload if needed.

The user confirmed **standard OpenAI policy** should apply because enhanced
project controls are unknown. This is a policy choice, not verification of
ZDR/MAM or deletion of historical stored responses. `store=False` and the
minimized projections are the application controls. No ZDR claim is made.
Actual push delivery remains unavailable with unconfigured VAPID keys; this
release does not silently enroll browsers or send test notifications. Native
bundle exports do not constitute a physical-device test or a store release.

## Broker compatibility recovery (historical initial attempts)

The initial attempt below was superseded by the completed binary-based,
queue-preserving Redis recovery in [the 18 December runbook](redis-broker-upgrade-2026-12-18.md).
Redis 7.2.17 and Python 3.11.18 are already live; PR #1769 does not migrate
the broker again. This section retains the failed attempt and its boundaries
as historical evidence, not the current cutover procedure.


The first release failed against the actual Redis 6.0.16 broker. Celery 5.7
requires Kombu >=5.7 and Redis >=6.2; pairing Celery 5.7 with old Kombu is not a
supported repair. The installed Ubuntu package was `5:6.0.16-1ubuntu1.2`, with
Ubuntu Pro unattached, so the newer ESM fixes were not present. See
[Celery 5.7 requirements](https://docs.celeryq.dev/en/stable/history/whatsnew-5.7.html)
and [Ubuntu Redis notice](https://ubuntu.com/security/notices/USN-9528-1).

The vetted migration target is `6:7.2.17-1rl1~jammy1` from official signed APT.
The replacement key fingerprint is `7D18B3118601AE8E7164060C1DAFBC586C45B649`;
the old key was revoked. Signature verification stays enabled. See
[the current Redis APT instructions](https://redis.io/docs/latest/operate/oss_and_stack/install/install-stack/apt/).
Host-private old/new debs, SHA-indexed cold RDB/AOF/config snapshots and failed
operator logs reside under `/var/backups/fomo-redis-20261217` (root-only).

The operator refuses unmanaged clients, replicas, staging or incomplete legacy
process sets; pauses API/beat, drains active tasks, stops workers and fences
all non-root TCP/6379 clients on both IP families. It snapshots while stopped,
retains the old config, suppresses package autostart, pins the 7.2 series and
validates bind/protected-mode/AOF plus persistent key counts before writers
resume. `probe_broker_protocol.py` touches only a previously empty local DB 15
and its private synthetic namespace; it never flushes a database. The probe
checks real unacked recovery and the actual stream-admission Lua. It also runs
against a separate Redis 7.2.17 instance **before** pausing production.

The legacy config has `daemonize yes`/`supervised no`; the new package unit is
notify-based without overriding those values. A root-owned systemd drop-in
explicitly supplies `--supervised systemd --daemonize no`, preserving the
security/data config. The exact command was tested using the signed package
binary, a private runtime directory and Type=notify, with active/PONG verified.

A Redis 7 snapshot must never be loaded by Redis 6. A pre-commit failure
restores old packages plus the SHA-verified cold snapshot while writers remain
fenced. Once writers resume, recovery is forward-only. A power loss/SIGKILL
requires operator recovery from the recorded phase, fence and root-private
snapshots; never automatically overwrite newer data. Broker maintenance and
Auto Deploy must have one exclusive owner. On 18 December the other Build
chat agreed to pause deployments while PR #1769 completes its release and QA.
