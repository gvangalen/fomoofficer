# Independent QA: own-local real-provider action18 on immutable 97d

Scope: read-only audit of the existing synthetic local matrix artifact and the matching owner-scoped records in the dedicated PostgreSQL lab on loopback 55440. No new model turn, dispatch, production request, protected fixture, or write was made.

## Matrix

The retained artifact SHA-256 is `8fe63ac912e28be6ec099fbad97284cbb003442afae173acc66ade338b7fc2b6`. It records 18/18 PASS across the 18 declared operations, one attempt and one dispatch per case, 18/18 poll/SSE parity, 18/18 foreign-owner rejection, and 18/18 confirmed execution and idempotent replay. It reports zero broker orders, Live trading calls, and production connections. This is local synthetic evidence, not a protected or live QA verdict. The earlier 16/18 remains retained separately.

## Profile

The discovery subrun is a completed READ with one model-selected `get_my_profile_and_risk_style`, a targeted question, no proposal/action/execution, and an unchanged profile. The exchange answer, terminal text, and stored run response match exactly (SHA-256 `e0945921b3a37e728fe918132b93e337494c13724330a271e0a3fec84b3eaa29`). Its prompt asks the assistant to first ask for goals, experience, and preferences; it is a separate subrun from the exact natural pending-slot chain.

The pending-slot chain uses the exact two messages `Help me mijn traderprofiel te maken.` then `Ik ben beginner en wil vermogen opbouwen met periodieke inleg.` in the same owner/conversation. The first is `clarification_required` with missing `profile_fields`; the second closes that slot and reaches a proposal with the bounded enum fields experience=beginner, goal=wealth_building, style=dca_investor. The fields correspond to the current follow-up message. The artifact records no profile mutation before explicit confirmation, then the ordinary proposal, confirmation, execution, and replay checks pass. The action proposal response is assembled by the existing proposal path; its text is not byte-equal to `responses_exchange.answer`, so this test does not claim unchanged Main prose for action proposals.

## Confirmed strategy update and follow-up

After confirmed `update_strategy`, the follow-up in the same conversation is a completed READ. The actual model tool trace contains one `get_previous_confirmed_strategy` call with empty model arguments. Its aggregate is `partial`, while its exact setup and linked strategy child results are both `completed`; unrelated market/bot children are unavailable. The owner-scoped DB strategy and setup share the run owner, the strategy links to that setup, and the typed strategy result and current DB row both contain the test amount EUR 120. The execution row is `update_strategy/succeeded` for the same owner. Both relevant tool-call start/completion clocks are timezone-aware and strictly later than execution completion. The typed strategy result has an `as_of` value, but its displayed clock alone is not treated as an attested physical or UTC instant.

The original final Main answer, exchange answer, terminal response, projection, and stored run response are byte-identical (SHA-256 `7eb0f6815edd55eecda873bbcf184c57fca4de6b39f852412e26e32fff88e9d1`) and mention the saved test amount. Measurement state is `measurement_only=true`, outcome `no_flag`; no after-answer replacement is observed on this READ.

## Limits

The summary artifact does not contain every raw SDK frame or browser DOM. This audit proves the recorded owner-bound tool choice, completed source children, post-execution read clocks, and database/output parity. It does not certify general model quality, authenticated live HTTP ingress, Celery dispatch outside this own local runner, or protected QA. The profile discovery and natural pending chain are distinct observations. No selected retry appears in the 18 declared case records; this is bounded to those records.

Scoped verdict: ACCEPTED for the own-local action-contract evidence, with the limits above. The separate backend fixture failures and independent live QA remain open gates.
