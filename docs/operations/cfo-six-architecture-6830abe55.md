# Architecture review — clean pin 6830abe550ba802d1bec0fd9a8fd7b46eba7ef58

Read-only delta against `6b138fa83` in `cfo-known-context-closed-question`. Reviewed `_page_bot_reference_is_unqualified`, its callers in the owner page selector and partial-answer wrapper, and new exact controller negatives. No source/test edits, production or protected data, provider calls, or release acceptance. Build reports 1,414 six-module passes; I did not repeat them.

## Scoped source clearance

The earlier arbitrary question-tail loophole is closed in this delta. Both the explicit physical-page branch and personal/deictic bot branch now pass a comma question to `simple_reference_question`, which requires the **entire coordinated clause** to match a bounded property/state question. The state-plus-question form similarly checks the complete state clause and complete remainder. “Mijn BTC-bot, waarom heet hij rustr?” and its state variant no longer authorize the open page ID. The original physical-page questions about linked strategy and Paper-order capability remain expressible as a coordinated set of recognized clauses.

This changes only whether a page ID may be used as a hint. It does not create owner authority: `_workspace_bot_plan_selector` still resolves the bot, strategy and setup for the current owner. The user's explicit pair remains a separate score subject, and the partial-answer path still requires owner-matched read metadata and keeps missing relations as `clarification_required`. No action/execution gate, source clock, or portfolio value rule changes here.

No concrete structural blocker found in this narrow delta. This is intentionally a bounded grammar; less familiar but valid question wording may fall through to ordinary owner resolution. The failed prior backend/source reports remain evidence until fresh full gates pass. B34 historical attribution remains UNVERIFIED.
