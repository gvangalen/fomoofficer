# Security and structural source review — b2e21bbd93d113a390f44ac3ead3ec16787ca8bf

**Verdict: NOT CLEARED (P2 actor-selection blocker).** Read-only review of the clean combined source pin at `/Users/gvangalen/.codex/worktrees/cfo-context-parity-integrated-92c/fomoofficer`. This is source assessment, not provider, full-suite, CI, deployment or live acceptance. No source, DB, HTTP, protected QA or provider writes were made.

## Confirmed P2: excluded bot becomes a second selected actor

The new shared `positive_bot_ids` correctly excludes directly negated bot IDs. The two-bot FrontDoor binder and the early run finalizer still derive IDs from a raw `bot #digits` regex, including excluded IDs. For the read-only request `Wat was het laatste besluit van bot 11115, niet bot 11117? Lees alleen.`, `positive_bot_ids` returns `{11115}` but `_bind_bot_decision_evidence` emits `_latest_bot_decision_ids=[11115,11117]`. The execution boundary recomputes two IDs only when the positive set has size two, so this stale private selector remains. The owner adapter then reads both owned bots.

I reproduced a wrong final result with the public two-bot history fixture: requested bot11115 was bound to BTC/EUR; explicitly excluded bot11117 was an unbound ETH bot. `_minimal_read_answer` returned **completed** and asserted that at least one named bot lacks a fixed pair. The ambiguity is introduced solely by the excluded actor. This is wrong personal evidence selection; I found no cross-owner exposure. Use the same positive ID set in FrontDoor and finalizer, and remove any private two-ID selector when the current request does not positively name two IDs. Add a binder→execution→finalizer regression with a directly excluded bot and one bound requested bot.

## Other examined boundaries

- The two previously measured early-return defects are closed on this pin: a completed same-ID bot/decision conflict now yields `clarification_required/current_owner_sources_conflict`; mixed cash or portfolio/profile questions no longer return a completed bot-decision-only answer. The narrow single-bot factual question still completes when its source is coherent.
- Two positively named bot IDs are re-bound from the actual message at `read_review_history` execution, with owner repository selection and no page/feed/singular pair authority. The dated cross-asset window filters both latest and referenced decisions to the two requested IDs; a third owned bot is excluded. Its public seam test passed.
- The new single-ID factual decision read bundle adds active setup, linked strategy, linked bot, bot status and full owner inventory. The resolver binds explicit bot ID through owner-scoped bot→strategy→setup lookup; a missing/foreign bot does not turn the latest setup into its parent. Those dependent reads do not themselves certify a plan: the final answer still needs source graph and turn checks. I found no action or auth expansion in this delta.
- Partial current-plan identity after a source-only answer is independent of score/quote values but remains bound to completed owner setup/strategy/inventory, visible setup name/pair and a clarification terminal. Full coaching still requires the score and other source guards. The preceding response is constrained to owner, conversation and immediate turn before use. `_previous_visible_strategy_subject` binds the visible EUR amount to the saved owner strategy and fresh rereads; it does not carry a score or grant an action.
- Frontend/mobile/ops contain the already integrated client release; this review targeted the new backend source changes and the client→server selector boundary. I did not perform a full UI or mobile quality review. No new public client authority over bot IDs is required for the reviewed path.

## Own checks

Read `docs/agents/security.md`, `docs/agents/architecture.md`, FrontDoor, bot subject claims, tool execution, owner review adapter, read executor, entity resolver, run finalizer, partial subject certificate, and the three new public test modules. Ran those modules independently with the compatible local venv: **45 passed**. Ran in-memory controller probes for the raw same-ID conflict, both mixed-topic questions, dated two-bot cross-asset selection, and the excluded-bot counterexample above. No protected fixtures were opened.

## Required next action

Correct the excluded-bot selector mismatch in a new pinned source version, then rerun the owner/actor regressions and request fresh independent source review before full release gates are treated as final.

## Additional confirmed P2: model/page asset suppresses a single explicit bot

For `Wat was het laatste besluit van bot 11130? Lees alleen.`, a model read `get_decision_history({"asset":"BTC"})` on a BTC page is bound by FrontDoor to `{asset:BTC, bot_id:11130, _latest_bot_decisions_only:true}`. In a pure owner-repository adapter probe, bot11130 has a saved SOL/EUR latest decision. `ReviewToolAdapter.execute` returns `latest_bot_decisions=[]`: its singular-bot branch requires both ID equality and the model-selected BTC asset. The added owner bot→plan reads can resolve SOL correctly, yet the requested decision is missing from history. This is a false unavailable result from an untrusted asset selector. Keep the explicit owner bot as the history subject, compare any *user-written* contradictory asset/pair separately, and do not let page/model asset filter out that bot's own decision. Missing/foreign bot must remain unavailable.

The verdict above is NOT CLEARED for both measured actor-selection P2s. No third source blocker was established in this pinned review.
