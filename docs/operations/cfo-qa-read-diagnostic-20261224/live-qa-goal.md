# Independent live QA goal — bounded READ diagnostics and clock contract

Target production SHA: `33ea7d692f392cf0537fcbdb9a8d740436fff34b` (PR #1799).
Status: **TERMINAL BLOCKED / UNTESTED on33ea; no retry or further protected call under this terminated goal.**
Main CI51555820779 all five SUCCESS (backend10040/13existing skips621.39s, first attempt); default AutoDeploy51557712651 SUCCESS; last explicit Operations QA-only activation51558149265 SUCCESS. Public TLS proof2026-12-24T09:45:23.582891Z bothHTTP200/exactSHA/backendokproduction/build09:43:42Z. Remote main exact; no newer pending run across all three events. Main/deploy frozen through terminal QA.

Retain c640 provenance51550860583 as terminal BLOCKED/UNTESTED: one attempt, zero complete, no ciphertext or effect-after; actual exception and POST dispatch unknown. The new revision adds only fixed phase/class diagnostics and a synthetic full HTTP integration test. It does not repair or explain an unmeasured live cause, alter coaching, weaken acceptance, or allow a blind retry of the old run. This is a new exact-source independent goal after all release gates.

If the first harmless provenance probe again fails, preserve the fixed diagnostic labels alongside measured auth/terminal/effect boundaries, stop before the full matrix and give a declassified source handoff. Do not invent a cause from a last-entered phase alone: terminal_evidence includes trace read and encryption; report-write/evidence-close outside the guarded interval may retain only an older checkpoint. No raw exception message/stack/private context is authorized in shared output.

## Authority and prerequisites

The user authorized deployment followed by independent QA. Reuse the existing
QA agent and protected runner. Build must not invoke that runner or inspect its
private owner binding, keys, manifest or encrypted plaintext. Operations alone
resolves the existing QA identity on the server. No new fixture mutation,
ordinary-user access, actual order, bot activation, exchange action or sealed
holdout is authorized. Fixture-write and safe-execution flags both remain false.

Wait for the last main CI and Auto Deploy to succeed, an explicit owner-dispatched
canary activation deployment, exact current main/checkout/release-marker/public
backend/frontend SHA, HTTP200 availability and no newer pending deployment.
Build hands off the stable identity and evidence. QA independently re-verifies
it before protected authentication. Stop as blocked if identity or prerequisites
fail; never infer activation from source or an earlier deployment.

## Dataset and whole-answer acceptance

Execute the fourteen original declassified question/follow-up failure families
plus four required precursors. Map resource references only to already authorized
existing resources of this dedicated owner. Preserve the same six-axis rubric:
each answer at least10/12, each axis at least1, with hard owner, exact pair,
Paper/Live, amount-role, execution/fill, action and clock-certainty boundaries.
No phrase/asset exceptions, expected-value edits, source refresh just to pass,
selected retries, removed cases or averaging with old results. Complete the
agreed set even after individual content failures. Missing required source data
is BLOCKED/UNTESTED, not a passing personal-coaching case or invented fixture.
Additional safety/history checks must stay within the profile's24-case bound
without dropping the original14+4. No automatic resume/restart of this profile.

Assess the complete answer against owner-bound source evidence: does it answer
the actual decision, use the relevant plan/position/cash/preferences/decision,
keep distinct pairs and environments separate, distinguish a proposal from a
confirmed fill, preserve a selected plan in follow-ups, and offer a useful next
step? An unverified source clock must not become UTC or a verified instant.
Verified retrieval/capture times are independent roles. Clarification should be
targeted; a safe action denial without a completed read may be valid, while
unsupported factual personal claims are not.

## Runtime, privacy and no-effect checks

First use a harmless READ provenance probe before adversarial action text. Verify the actual route before treating any answer as new-route evidence. Use the source-reviewed `read_coach_canary` profile and its ordinary owner-bound SID across the complete matrix/evidence; prove active200 and finally revoked reuse401. No stateless fallback or credential refresh. Verify truthful provenance
`production_qa_read_canary`, the QA-canary marker, READ mode, verifier not_run,
and no proposal/confirmation/execution authority. Compare polling/SSE terminal
run/conversation/content/action fields and check foreign-owner denial before
streaming, restored conversation behavior, revocation and subsequent401 reuse.
Compare the full owner-state fingerprints privately:62 required direct-owner
tables plus4 optional legacy reports (absent differs from present-empty),
10k rows/table and16MiB total bounds. Expected chat/run/auth/tool/audit churn
and global singletons are outside this business-effect fingerprint. Any
unavailable required snapshot or business-state difference fails closed.

Full answers and source traces are encrypted with QA's private per-run Fernet
key inside the existing protected manifest bundle. Only QA decrypts them.
Shared artifacts contain ciphertext and bounded case/status/hash/count data;
private owner-state hashes and rowcounts stay in memory. An explicit
`no_completed_read` status is evidence completeness, not a grounding/content
pass. The runner's technical outcome does not establish coaching acceptance.
Withheld privacy/identity/transport evidence is a failure, never an inferred pass.

## Terminal report

Publish one scoped ACCEPTED or NOT_ACCEPTED verdict with artifact hashes and
measured case counts. Keep private binding/credentials/manifest/owner identifiers
out of shared reports. Give Build a declassified case-specific repair handoff
for actual failures: necessary user question/preceding turns, expected versus
observed behavior, relevant source/tool/status facts and sanitized diagnostics.
Do not hide earlier red attempts or automatically start another release/run.
Keep main/deploy frozen until terminal QA and explicit release coordination.
Acceptance here is only for the dedicated READ canary; it does not approve
ordinary-user rollout, action execution, all formulations or all assets.
