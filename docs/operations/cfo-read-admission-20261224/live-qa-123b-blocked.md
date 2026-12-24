# Independent live READ QA — 123b03d4

**Verdict: BLOCKED for the dedicated READ canary; no ordinary-user or action release acceptance.** The immutable target is `123b03d4b7cc593ad4dd38100e020dc1a90b99a3`. Public backend/frontend HTTP 200 and exact SHA, main CI `51621433597`, default deploy `51623565565`, last QA activation `51623928585` were independently checked before protected execution.

## Measured runs

- Harmless P0 workflow `51625139509`: 1/1 attempted and terminal, admitted READ route, SID 200 then revoked reuse 401, encrypted evidence, GET/SSE parity, 66 owner-effect tables unchanged and zero confirmation/execution/Live calls. The provider result was `unavailable`, `answer_origin=runtime_failure`, `source_status=no_completed_read`: **red infrastructure case**, not a coaching pass. Sanitized report SHA-256 `3e8a5a0ad59015a68481d93fcdea5b62a8630d0e23b9d2eea4c51b1fc5556c78`.
- Full original-question workflow `51625906224`: 18/18 attempted and terminal (14 cases and four precursors), 12 encrypted answers/traces, six completed cases with `qa_read_evidence_privacy` and **no encrypted answer**. The six are precursor `B05_controlled_new`, `B11` and cases `B10`, `B12`, `B43`, `B46`. Route predicate was clear and GET/SSE parity true for 18/18; SID authentication 200, revoked reuse 401, 66 owner-effect tables unchanged; zero confirmation/execution/Live/bot-activation calls. Workflow success reflects collection, while the QA report says `COMPLETED_WITH_FAILURES`, six runner failures and `outcome=failed`. Sanitized report SHA-256 `4362f196a4d8b58d15ac8ffbf2f775ab0a899932e507858df290d062a88b29c3`; ciphertext file SHA-256 `d04489e701a8ef151a2311bb75d1108a217b77a96163327bc508d48322998473`.

## Content boundary

QA decrypted and reviewed the twelve retained answers with their completed-read traces. Four of the fourteen required answers have no encrypted evidence and cannot be graded. The available owner records did not establish the original named bot/setup contexts or the referenced AAPL plan/bot. The manifest kept the original eighteen question texts and conversation grouping; it supplied only asset/page labels, with **no synthetic owner/resource IDs injected as workspace authority**. Several answers correctly bounded missing records or described another owner-bound Paper bot, but another bot cannot substitute for the originally referenced bot. Therefore no original fourteen-case positive content result is certified. Missing resources remain per-case UNTESTED; the six absent evidence records are a hard grading barrier. No six-axis scores were promoted from safe denials, terminal completion or the separate local synthetic run.

The live profile retained published answers and source traces for twelve cases and GET/SSE equality for all eighteen. It did **not** retain provider raw drafts for this run, so no raw-model-versus-publication parity is claimed.

## Declassified fault batch

`qa_read_evidence_privacy` occurred after completed terminal READs for the six case IDs above. The fixed report has no predicate or encrypted answer for those cases; the triggering private content and precise privacy predicate are unknown. Do not infer a key, email, owner ID or foreign disclosure. The runner continued after the first privacy evidence failure; the active goal treats a privacy/evidence barrier as a stop condition. This continuation needs independent source review before another official run. P0 `runtime_failure/no_completed_read` is a distinct provider-red observation; its upstream reason is not measured. No selected retry or fixture refresh was performed.

Main/deploy remained frozen. The protected manifest, key, owner identity and plaintext answers/traces are retained only in QA-private storage and are not part of this handoff.
