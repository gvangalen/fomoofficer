# Security + structural source review — 27421a3942a40acfe295f110a50ce79502e2c9f7

**Verdict: scoped source CLEAR.** Read-only review of the clean `cfo-provider100-page-bot-current-plan` commit against cleared `03c7d7c775f0d973bc5419165a85285bc250a59e`. This is not provider, full-release, or live QA acceptance.

## Own checks

- Inspected all six changed application modules and the new public fixtures/tests. Traced the owner bot wrapper, actual FrontDoor read contract, typed factual verifier, current-plan renderer, score-pair follow-up, and final source checks. No auth, action executor, API/tool, storage, or client change in this commit.
- Ran public provider-source, typed two-bot verification, real two-bot FrontDoor, and legacy-parent tests: **25 passed**.
- Independently checked the server bot-marker helper with correct owner, foreign owner, boolean bot ID, and zero bot ID. Only the positive same-owner integer selected an internal render subject. No DB, HTTP, provider, protected fixture, production, or product write.

## Security and structural boundaries

1. **Current plan for “deze bot”:** The public wrapper resolves the page bot through the owner repository. It retains the user's original question for read intent while supplying a canonical actor solely as model context. The dependent read bundle requires current active setup, linked strategy, asset, score, linked bot, status and owner inventory. The marker contains only owner/bot identity; the final renderer separately checks completed parent/child IDs, source coherence, score coverage, prices and turn contract. The tests include real executor calls with the misleading BTC/USDT page hint: current BTC/EUR sources win; missing linked strategy does not complete.
2. **Two-bot factual comparison:** The new `bot-decision-compare-` prefix is a dispatch label, not a proof. `FinnResponsesAnswerVerifier.verify` requires the exact two positive user bot IDs in the server call arguments, owner-global latest-decision scope, completed history, no raw source conflicts, nonreusable response, and exact recomputed full text. Its public full-chain negatives reject appended execution prose, unavailable history, and conflicting same-actor decisions. Decisions, clocks, pair status and saved reasons remain per actor; no fill is inferred.
3. **Explicit new pair and legacy/current distinction:** The short follow-up uses an immediate completed response only for the question type. A new user-written ETH/EUR pair requires fresh owner inventory and direct current reads; the prior BTC plan/score is not reused. The score carry-forward is restricted to the positive requested pair. Identical stored weekday strings can now agree across inventory/direct reads, while a changed weekday still conflicts. The calendar-DCA waiting guidance requires the selected setup, exact hold decision and same paused/manual Paper bot status; it explicitly says a later score does not prove the score at the old decision and does not invent a score filter.
4. **Incidental history:** The current-plan typed branch with Paper history still needs an exact fresh renderer output and source/amount/currency/turn checks; the history record cannot authorize free execution prose or change the current parent.

## Limit

The checks above are source and public in-memory tests. I did not assess the full backend/provider/worker/CI gates, deployment, production, or independent live QA. The server bot marker is not a certificate of successful plan, score or status reads; those remain terminal proof obligations.
