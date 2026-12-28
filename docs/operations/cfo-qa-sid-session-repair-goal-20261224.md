# Protected READ QA: ordinary SID lifecycle repair

Status: source reviewed; integrated local/full CI gates pending.
User goal remains merge/deploy the clock/facts repair and independently test its
fourteen failure families plus four precursor turns. The first release199958
was deployed successfully, but QA was BLOCKED before any case because the
runner followed a valid revoked SID preflight with a legacy token lacking sid.
That live verdict remains blocked, not a coaching pass or14 failed answers.

## Repair scope

Only the protected QA runner and synthetic tests change. The READ profile uses
one existing ordinary owner-bound SID session for authenticated preflight,
manifest/cases, GET/SSE and encrypted evidence. It never falls back to the
legacy stateless issuer. The existing helper still defaults to five minutes for
short auth/transport checks. A finite positive READ matrix deadline <=4800s
produces a TTL of ceil((deadline+600)/60), max90minutes; JWT and DB expiry match
exactly and remaining lifetime is checked before dispatch. Finally always
revokes this specific session and proves same-token reuse401. Cleanup/reuse
failure forces a failed report/CLI1. No refresh credential is issued.

Existing fixture marker, active user, no exchange keys/no Live bots, normal
JWT signature/type/SID/owner/expiry checks remain. No authentication bypass,
new binding, privilege, owner mutation, financial source change, coaching
rewrite, question/asset exception, ordinary-user change or global rollout.
Legacy other profiles retain their existing behavior; this is not blanket
legacy QA-auth clearance. Build performs no protected production call.

## Validation and release

Source f05b4b6d3bc8019e68dd52cd3aced28da4d454a2 is independently scoped-cleared by
QA and Security/Architecture. Author focused196 tests and independent direct10
pass, using the real ordinary validator with synthetic registered sessions,
not an always200 bearer mock. Tests cover live/revoked/expired/missing SID,
wrong owner/SID binds, full main-profile success/error/privacy/transport,
remaining lifetime, deadline bounds and cleanup failure.

The integrated candidate must retain identical deployed199958 product service,
API/auth utility/schema, frontend/mobile/Ops/workflow bytes. Existing provider
14+4 twice, worker18/18 and web evidence applies only to those identical product
bytes. Run integrated owning tests and applicable backend suite, exact-head CI,
main CI, last AutoDeploy and explicit Ops QA-only activation, then verify both
public HTTP200/SHA. Do not waive any source failure, skip or deadline to pass.

Reuse the same independent QA agent after the new exact public revision is
stable. Its new immutable evidence goal preserves original14+4, rubric and hard
clock/pair/owner/Paper-Live/amount/fill/action boundaries, first harmless READ
provenance, encrypted full answers, owner-effect equality, GET/SSE/foreign404
and revoked401. Both fixture flags false; no new fixture writes or sealed set.
Only QA uses the approved protected workflow and private key/manifest. Missing
required evidence is BLOCKED/UNTESTED. Do not treat source/local/technical
success as live coaching acceptance. Keep the candidate frozen through the
whole independent verdict; retain the199958 blocked report and all earlier reds.

## Retained full-suite regression and guard-order correction

Integrated42ec6/7deffe full backend is retained red:9failed/10027passed/10existing
skips,532.87s. All9 are the existing transport-audit session test: unsafe fixtures
must mint no token and INSERT no session; the successful transport-exception
fixture must be revoked. Signing was incorrectly moved before those guards,
and the old valid-case token stub was not a real JWT for the new decoder.

Source b9a34529af4ac1b9ae59ef673da6b41f5876ed8e restores mint/decode AFTER
all fixture and own/foreign-run guards, before INSERT in the same DB context.
The original no-mint/no-INSERT and exception/revoke/count assertions remain.
The valid-case test wraps the real signer under a synthetic key and decodes
actual claims; no fake decoder or weaker assertion was introduced. Independent
QA/Security scoped-cleared the exact delta (63/38 tests); author combined
owning249 passed. Fresh integrated owning/full-backend and exact CI remain
required before merge. The live199958 matrix is still BLOCKED/UNTESTED.
