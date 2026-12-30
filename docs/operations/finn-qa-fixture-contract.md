# FINN QA Fixture Contract

Status: canonical

## Purpose

This contract defines the approved identities used for authenticated FINN
release validation. It prevents an agent from selecting an account by email
pattern, role, recency, or any other heuristic.

## Canonical Identity

The production secret environment must define two distinct numeric identifiers:

- `FINN_BUILD_SMOKE_USER_ID` for the Build-only authenticated smoke;
- `FINN_QA_USER_ID` for independent QA cases defined by the active QA goal.

Both values are server-only and must not be committed, printed, copied to a
workstation, or included in test artifacts. The bindings must never resolve to
the same account.

The designated account must:

- be a non-administrative, non-production-user QA fixture;
- have only the normal FINN permissions required by the runtime gate;
- be isolated from ordinary user data;
- have a documented safe fixture workspace and bot state;
- remain non-live by default.

There is exactly one active fixture of each kind per production environment.
Changing either binding is an operational change: update the server-side
secret, verify the account, and record the change in the deployment handoff.
Do not infer a replacement from the users table.

### Bound manual-trade proposal fixture

The separately authorized `manual_trade_fixture_prepare` protected QA profile
may add only owner-scoped data to the existing marked `FINN_QA_USER_ID`. It
never changes the server binding or creates another login. It sets a marked
daily swing-trader profile, adds clearly named QA trade setups for BTC/EUR,
ETH/USDT and AAPL/USD, and configures one catalog-backed macro, technical and
market indicator per target. The two pre-existing linked BTC/EUR setup rows
and their links remain unchanged. The new BTC setup has a broad 0–100 band
for a review card. After genuine scores are built, the marked ETH setup gets
a near-miss band for reduced risk and the marked AAPL setup gets an
out-of-range band for wait advice. These bands come from verified scores and
are checked on retry. They do not establish whether the original BTC setups
match the market.

Preparation uses real dated provider or exact-market sources and canonical
score builders. It requires a protected run on the exact deployed SHA,
`manifest_id=none`, `allow_fixture_actions=true`, and
`allow_safe_fixture_execution=false`. No broker order or Live bot is allowed.
The host keeps a private 0600 phase journal. A retry accepts only identical
marked profile, setup and configuration rows, and stops on drift or missing
source evidence. This fixture is persistent so saved QA plans and failed
evidence are not erased automatically. Independent QA must select the named
setup explicitly and verify the original BTC setups' selection paths separately.
The stock market reading is inserted only when none exists; the marked
indicator configuration records its exact reading ID. A retry reuses only
that linked reading and refuses an unlinked or additional AAPL reading.
Provider helpers may also mark the owner's market and technical onboarding
steps complete. The fixture never changes another user's onboarding state.

### Temporary authenticated manual-trade matrix owner

The user's later, explicit authorization permits one temporary QA child for the
manual-trade acceptance matrix when the bound owner's existing evidence would
be affected by fixture preparation. The server secret remains bound to the
original QA owner. Under the host-wide protected QA lock, the
`manual_trade_temporary_matrix` profile verifies that original marker, creates
one random-namespace, non-admin child with no exchange keys, bots or orders,
then sets `FINN_QA_USER_ID` only in its private matrix subprocess. The child
receives a daily swing profile, genuine exact-market evidence and marked
BTC/EUR, ETH/USDT and AAPL/USD setups. The BTC choices intentionally require
a setup-selection turn in the QA-owned manifest.

The child bearer is scoped to FINN run/proposal endpoints, a bounded JWT TTL,
the active child lease and the `create_manual_trade_plan` proposal operation.
It cannot publish, confirm or execute another operation. A complete successful
matrix requires all child runs to be terminal, a fresh token to return 200
before revocation and 401 afterward, zero broker/Live effects, deletion of
all exact child-owned rows, and
an unchanged hash of the original QA owner's rows. The private journal binds
the run namespace and SHA; crash/retry revokes and quarantines a child instead
of replaying matrix writes. Failed or uncertain matrices keep the child
inactive for QA diagnosis. The separately protected
`manual_trade_temporary_diagnose` profile reads only the exact prior namespace,
quarantined child state and a sanitized summary of its private child checkpoint.
The workflow never auto-restarts these one-shot temporary profiles.
`manual_trade_temporary_cleanup` can remove only that exact marked,
quiescent child after QA diagnosis; it does not accept a manifest or execute a
trade. Seven nullable owner columns in indicator, rule and log tables receive
`ON DELETE CASCADE NOT VALID` foreign keys only where none exists. Existing
foreign-key delete actions stay intact; cleanup deletes this child's rows under
an owner `FOR UPDATE` lock before deleting it. Historical orphan rows remain,
new owner writes must reference an existing user, and late writes after child
deletion fail. Global scoring and market sweeps skip this QA marker; explicit
owner-scoped source preparation remains available. Neither profile authorizes
changes to ordinary users or Live trading.

### Inactive synthetic score probe owner

The user-authorized `score2_stale_paper` protected QA profile may create one
temporary **inactive** synthetic owner per run for data isolation. It is not
an authenticated Build or QA fixture and receives no token or exchange key.
The runner first verifies the bound `FINN_QA_USER_ID` and its protected marker;
the synthetic owner is identified only by a random run namespace and its own
`qa_fixture` marker. No ordinary user or shared market row may be changed.
The normal bot dispatcher selects only active users, so it cannot schedule
this inactive owner. The profile calls the canonical scorer and assesses only
its manual Paper bot; it never calls an exchange or activates Live mode.

Successful validation may remove only this run's synthetic rows through the
exact owner-and-namespace-checked cleanup in the protected probe. On failure,
the bot is disabled and data is retained for diagnosis. Removing a failed
probe requires a separately authorized protected fixture reset, never an
automatic retry that erases failing evidence. This exception does not permit
a second login fixture or change either server binding.

### Inactive synthetic automatic Paper history owner

The user-authorized `auto_paper_trade_history` protected profile has the same
bound-QA-account and namespace requirements. It may create one separate,
inactive synthetic owner with no exchange keys, one auto Paper bot, EUR 100
virtual funding and one EUR 50 Paper buy. Its only execution call is the
canonical automatic Paper executor with `is_live=False`; it checks the
owner-scoped order, ledger and account trade-history projection. It never
changes shared market rows or ordinary user data, activates Live mode, calls
an exchange, or grants the synthetic owner a login token. The general FINN
safe-execution allowlist remains unchanged.

The protected workflow requires both per-run fixture authorization flags and
an active QA goal naming this exact test. The probe deactivates the bot and
retains failed evidence. Successful cleanup requires an exact owner marker
and run namespace and commits bot deactivation before deleting fixture rows.
See [the runner contract](finn-production-qa-runner.md) for its sanitized
evidence and coverage limits.

### Inactive synthetic Portfolio Paper FX owner

The separately authorized `portfolio_paper_fx` profile may create one
inactive, random-namespace owner with no login token or exchange keys and
EUR 100 virtual Paper cash. Only after checking existing dated non-EUR market
and FX sources does it make one Paper buy, then reject a replay of that same
decision. It cannot write shared source rows, ordinary user rows, or Live
orders. Both per-run fixture authorization flags and an active QA goal naming
this exact test are required. Success deletes only its marked owner and rows
after bot deactivation; failure retains inactive evidence for authorized
reset. The [runner contract](finn-production-qa-runner.md) defines its
sanitized output.

## Token Handling

The existing
`backend/trading-tool-backend/backend/scripts/qa_issue_finn_token.py` helper
is the only approved bearer-token issuer for these gates. Invoke it on the
production host with the user ID appropriate to the caller inside one
non-logging shell process.

- Disable shell tracing before sourcing secrets or issuing a token.
- Capture the helper output internally and pass only `access_token` to the
  next gate process through an environment variable.
- Never print the helper JSON, token, Authorization header, email, or user ID.
- Do not write the token to files, command history, repository artifacts, or a
  local shell.
- Unset the token immediately after the gate terminates.

If either required binding is absent, malformed, inactive, or does not identify
its approved fixture, the corresponding gate is blocked. Do not select a
fallback user, mint a local JWT, or use a browser cookie. Missing fixture
bindings may be restored only by Operations under explicit user authorization
through the protected `FINN QA Fixture Operations` workflow. Its provision mode
creates distinct, designated, marked, non-admin Build and QA owners with
unknown generated passwords. It checks that neither has exchange keys and
writes bindings only to the server secret environment. It never prints or
exports owner IDs. Re-running may use only those exact marked owners; different
existing accounts are never selected. Run `auth_preflight` after provisioning
before any product cases.

## Fixture Safety

### One-Plan Copy Coverage (2026-12-30)

The public [copy QA contract](plan-copy-qa-contract-20261230.json) is test
material only. It grants no new fixture/session, ordinary-account writes,
protected copy execution or live activation. A future exact-SHA goal must
name the existing authorized owner, permitted routes and bounded copy writes,
and record cleanup/quarantine and unavailable surfaces before executing them.
The user's subsequent protected-owner-only consent is recorded in the bounded
[UI goal](plan-copy-live-qa-goal-20261230.md). It authorizes intent, not activation:
that goal still requires exact-SHA handoff, independent server cohort evidence,
normal web/native sessions and supported cleanup. Legacy registry profiles
remain copy-proposal-only; no runner execution rights are expanded by UI consent.

Manual creation and CFO completion must produce one setup and exactly one
own strategy atomically. A copy first saves an inert independent draft;
confirming that draft is a separate step. Preserve the source revision,
strategy/curve ownership, bots, orders, decisions and historical links. Never
reuse the source's bot or invent a historical link. DCA confirmation must bind
`reviewed_amount.amount_eur` and the server-issued `rule_hash`; changing the
amount, even away and back, requires new acknowledgement. Trade copies need
new market-specific currency and levels.

Standalone strategy removal must be safely refused, not upgraded into deletion
of its complete plan. Expected component refusals still require unchanged
owner snapshots and replay evidence. Explicit complete-plan deletion, if ever
in scope, needs its own request and confirmation. A genuinely clicked current
`journey_reply` and an unsigned typed `ja` are separate cases, never interchangeable.

No existing protected fixture is reset or rewritten by this test-set update.
Historical QA manifests and results are retained. The official runner can
review/publish `copy_plan` only; copying through actual web/native UI requires
the later authorized UI goal, not protected-token reuse as a browser login.

Before and after a runtime or QA run, take read-only snapshots of the approved
fixture records needed to prove no unexpected execution, trade, live-bot
activation, or business write occurred. The separately authorized automatic
Paper history probe expects exactly one owner-scoped virtual Paper execution;
every other execution remains unexpected. A proposal-only test is not an
execution test and must not confirm a proposal.

The fixture may be reset only through an explicitly approved fixture-reset
procedure. Never delete or alter records to hide a failed validation.

## Ownership

Operations owns the server-side fixture bindings. Build may use only
`FINN_BUILD_SMOKE_USER_ID` for generic non-sealed smoke cases; QA may use only
`FINN_QA_USER_ID` for goal-defined independent QA. Neither binding grants
Build access to the QA fixture or QA-exclusive sealed holdout. QA uses the
protected [FINN Production QA Runner](finn-production-qa-runner.md), so the
fixture identity and bearer token never leave the server-side process.

### READ canary deployment state

The derived READ-canary owner is resolved only by the remote Operations deploy
process. It is not returned to Build or copied into Actions artifacts. It does
persist in server-only PM2 process state and saved state; this is not a
memory-only binding. The canonical protected QA binding remains unchanged.
PM2_HOME must be an owned non-symlink directory (0700); dump.pm2 and its backup
must be owned single-link regular files (0600). Raw runtime inventory uses fresh
private temporary files removed on success and failure. Secret sourcing and the
binding helper disable shell tracing, including when a secret file enables it.
Rollback and default-off deployment clear the derived binding and rotate the
saved state twice so the backup cannot resurrect a prior canary.
