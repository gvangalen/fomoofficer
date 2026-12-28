# Temporary three-turn live diagnosis

This is observability for the explicit three-question ordinary-user diagnosis,
not a coaching repair or general analytics rollout. The protected FINN runner,
its identities, admission rules and holdout are unchanged. Independent QA owns
the ordinary UI test, recipient private key, decryption and four-stage verdict.
Build does not invoke this export workflow or read raw decrypted traces.

## Activation and expiry

After exact-main successful CI and ordinary Auto Deploy, Operations may use the
owner-dispatched Auto Deploy inputs `activate_live_diagnostic_capture=true` and
`live_diagnostic_qa_public_key` containing only the approved QA **public** raw32
Base64 key. `activate_read_coach_qa_canary` must remain false: these questions
must follow the ordinary route. Never put a private recipient key in Actions.

The trusted remote shell binds the recipient and derives protected-owner
exclusions privately, before the existing canary binder consumes its identity.
Missing or overlapping exclusions reject activation. The grant expires one hour
after deployment configuration; application checks enforce expiry even if PM2
retains old environment. Ordinary deployment and rollback clear the grant.
The generated `.live_diagnostic_metadata.env` is untracked, owner-only mode0600;
its account exclusions must never be copied into logs, artifacts or commits.

The eligible current ordinary test user explicitly consents through the
`cfo_diagnostic=1` UI link. Eligibility, active verified user, current SID,
test-domain cohort and exclusions are server checks. A lease is owner/SID-bound,
at most twenty minutes and three new runs, with one server-bound conversation.
The opaque lease reference is only for consent/export, not model input or
assistant history. Stop, revoked authentication or expiry prevents new capture.

## QA-only encrypted export

This narrowly scoped Operations export is distinct from the existing protected
FINN runner. The dedicated `CFO Live Diagnostic Export` workflow retrieves only
the ciphertext of one explicit consent lease. It does not issue credentials,
log in as a user, start a chat, access a fixture or perform an order action.

Independent QA supplies the exact current main/live `release_sha`, the opaque
`lease_reference` shown after own consent, and the approved public-key SHA256
`recipient_fingerprint`. Only owner-dispatched main runs with successful push CI
are accepted. Pinned SSH host verification, current checkout/release marker,
public frontend/backend SHA checks and the exact isolated backend interpreter
are required. No checkout/reset/install or production data mutation is used.

Export while the lease and authentication remain valid. Then stop consent.
An expired/mismatched/revoked lease fails closed, without partial raw export.
The artifact contains encrypted envelopes, opaque references and fixed
counts/status/hash only; retention is one day. QA decrypts privately and checks
capture completeness before assigning any cause. Missing SDK calls, missing
browser receipt, overflow or storage failures are incomplete evidence, not proof
that the model did not run. The browser receipt is an untrusted observation,
separate from server publication and actual SDK output.

Use the four-stage meetlat for each of the same three questions. Report the
first evidenced deviation or explicitly `niet vast te stellen`. A complete
measurement can expose a bad coach answer; technical trace acceptance does not
mean coaching acceptance. No automatic 14+4 rerun or coach change follows.
