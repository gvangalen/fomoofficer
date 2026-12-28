# Security and structural source review — 5c5c68b4c565cf53c66f6b3806ee5d21f3361b67

**Verdict: NOT CLEARED (P2 same-decision source conflict bypass).** Read-only review of clean `cfo-typed-decision-cash` pin against e41. No product edits or HTTP, DB, provider or protected QA calls. This is source assessment, not live/release acceptance.

## Confirmed P2

The new `_minimal_read_answer` typed factual branch can complete an answer from `read_review_history.latest_bot_decisions` even when a completed `read_bot_status.latest_decision` reports a conflicting action for the **same bot ID and decision ID**. Its call to `current_owner_source_conflicts` returns an empty set when there is no completed inventory child: that helper currently derives `relevant_actor_ids` only from inventory children before comparing history and bot-status decision tuples. A supplemental inventory may fail, and the mixed bot+cash path does not require that inventory.

In-memory public reproduction: start with the supplied SOL bot11130 history, decision ID3146 action `buy` and incidental Paper fill. Add completed `read_bot_status` for bot11130 with `latest_decision.decision_id=3146`, action `hold`, same clock, without a completed inventory. `current_owner_source_conflicts(current,question)` returns `set()`. `_minimal_read_answer` returns **completed/factual_bot_decision** saying bot11130 decided to buy. Add a completed coherent owner Paper portfolio with €740 cash and ask `Wat was het laatste besluit van bot 11130 en hoeveel cash heb ik? Lees alleen.` The raw conflict check still returns empty; the new typed route returns **completed** with the incorrect `buy` action plus €740 cash. This is a same-saved-event contradiction, not a Paper-versus-Live temporal change. Compare same (owner-scoped bot ID, positive decision ID) history/status action and clock even when no inventory parent can be certified; otherwise refuse typed completion or ask a targeted source question. Do not infer a parent from the status row.

## Reviewed boundaries that held

- The new field parser fully consumes only a single named factual latest-decision request, optionally with cash, or the bounded negated-buy context. Other portfolio/profile/score/stop questions do not enter this completion branch. The early branch still checks read/evaluate polarity, rejects mutation/proposal, historical execution/date requests, and reruns time, entity, profile, price, amount, currency and turn-contract checks.
- The cash line is taken only from `known_read_facts` with one coherent owner-wide completed Paper portfolio. Its reused `_account_paper_snapshot_amounts` certificate checks Paper mode, EUR, finite nonnegative account amounts, valuation availability and `total = cash + position value`. Missing/conflicting/Live cash produces no completed mixed cash answer in public tests. It labels account cash separately from the bot decision and does not infer a fill or cost basis.
- Owner-positive bot selection, direct action negation versus actor exclusion, dated two-ID filtering, stale feed suppression and weekly reflection separation remain as previously reviewed. This delta adds no auth, client authority, proposal, confirmation, broker action, storage or new tool.

## Own checks and limit

Read exact three-file source delta, current owner-source conflict helper, the typed finalizer and revised public tests. Independently ran the three public context/parent test modules in the compatible local venv: **49 passed**. Ran in-memory controller probes for consistent SOL bot decision; missing cash; action-negated question; same-ID conflicting bot-status decision both with and without coherent Paper cash. The latter is a failing invariant absent from the passing tests.

The source needs a new pinned correction and fresh independent review. Full backend/provider/live gates cannot waive this source blocker.
