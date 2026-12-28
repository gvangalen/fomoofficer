# Security and structural source review — e41d9086737bc8196ac51a3d379b6ee277b7e667

**Security scope: CLEARED for the reviewed actor and money-source boundaries. Overall source/release: NOT ACCEPTED.** Independent QA has a measured P2: even with a completed owned bot decision and completed Paper cash read, the final answer can remain a generic clarification with incidental fill, position and cost facts. This review does not waive that defect or imply provider/live acceptance.

Read-only review of the clean `cfo-positive-bot-mixed-read` pin against d283. I made no product edits or HTTP, DB, provider or protected QA calls.

## Security and source findings

- `read_review_history` execution now derives positive bot IDs from the current user message regardless of the model's decision-only flag. It strips incoming private actor markers, rebinds one or two positive IDs, and sends `asset=None` for the bot-decision component. Owner repository lookup precedes ID filtering in `ReviewToolAdapter`. A BTC page or model asset therefore cannot remove the explicitly requested SOL bot from the decision component of a mixed cash question. Unknown/foreign IDs cannot select another owner's row. Dated referenced decisions remain filtered to the same IDs.
- The actor parser now binds `niet` directly to a bot reference. `Ik wil niet kopen met bot 11130` keeps bot11130; `bot 11130, niet bot 11131` excludes only bot11131. The prior action-versus-actor P2 is closed at the selector and public-controller tests.
- Cash evidence uses an owner-wide completed Paper portfolio. The existing `_account_paper_snapshot_amounts` certificate checks Paper mode, valuation availability, covered scope, EUR currency, typed finite nonnegative totals and `total = cash + position value` within one cent. Repeated snapshots must be materially coherent. With a selected bot, all observed actor modes must be Paper; an explicit Live question cannot get Paper cash from this helper. Cash is labeled as account-wide Paper cash, not as the bot's available spend.
- FrontDoor keeps the portfolio read supplemental and owner-wide while the decision read remains primary; missing or conflicting cash is not certified as a completed cash answer in the public tests. The early decision-only finalizer remains restricted to a closed factual question and raw owner-source conflict check, so a mixed cash/profile request cannot be prematurely marked complete by it. No proposal, confirmation, execution, auth, schema or storage authority changed.
- Weekly reflection and explicit review/event identifiers remain separate from the bot-decision ID filter in the reviewed execution path. A week-only read does not acquire a bot actor marker. The selected feed historical branch retains its specialized selector. I did not verify every compound review-ID phrasing end to end; this is a limit, not a source waiver.

## Structural assessment

The correction places positive owner-bot identity at the execution boundary, where it applies to both factual and mixed reads, instead of using the model-selected tool mode as authority. It reuses the owner-scoped repository and existing Paper account certificate. The independent QA result shows the final answer assembly still fails to combine two verified source domains into a useful complete response. Build's next change should address factual field coverage without weakening history, time, account or action guards.

## Own checks

Inspected the exact six-file source delta, FrontDoor binder, tool execution, owner review adapter, read executor, `known_read_facts`, Paper account certificate and finalizer. Ran the three public context/parent test modules with the local compatible venv: **49 passed**. These include mixed SOL bot + owner cash against a BTC page/model, missing and contradictory cash, explicit Live cash, action negation versus excluded bot, third actor and dated two-ID source, and mixed week reflection. No broader backend/provider/live claim is made.
