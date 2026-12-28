# Architecture review — c83214ef797af0ef360a0ec39f47be46fde172f0

Read-only review of the clean application delta from 45a1d2cdce27c419c3f3c3926610f7f9ba797b49 in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. **Not cleared:** the new factual portfolio projection conflates valuation time with read time. This is source review, not provider or live acceptance.

## Blocker: value is labelled current without its valuation moment

`render_verified_portfolio_value_cost_read` requires a valued current Paper account and bot but does not require, compare or render `valuation_as_of`. Its call to `render_coach_source_fallback(..., portfolio_bot_id=...)` emits `huidige positiewaarde (Paper)` and `Portefeuille uitgelezen op ...` from `read_at`, without the separate valuation clock. `portfolio_overview_service.py` derives `valuation_as_of` for held positions from the price source time, which can precede retrieval time; `valuation_available` is not a freshness proof.

I reproduced this through the full `_minimal_read_answer` with an otherwise valid owner/conversation-bound prior bot, current Paper snapshot `valuation_as_of=2020-01-01T10:00:00+00:00`, `read_at=2026-12-18T13:22:22+00:00`, and selected bot value €8/cost €10. It returned `completed`, reason `portfolio_value_cost_projected`, saying `huidige positiewaarde (Paper): €8,00` and only `Portefeuille uitgelezen op 2026-12-18 14:22:22 CET`. The 2020 valuation time was absent. The existing final source-moment guard accepted this. A user can therefore read the 2026 retrieval stamp as the freshness of the €8 valuation.

Smallest correction: keep value and registered cost separate, but include a verified `Waarderingsmoment` from `valuation_as_of` beside the distinct `Uitgelezen op` moment, as existing `finn_v2_bot_read_continuity.py` does. Require a parseable source moment for a numeric valued position or explicitly state that its valuation time cannot be verified; do not promote `read_at` to valuation time. Add a stale valuation versus recent read regression and a missing/invalid valuation-time case. No max-age policy or new read service is needed.

## Other reviewed boundaries

- Named plan inventory is appended only when a literal `setup_name` is supplied, as a supplemental owner-scoped read. Existing exact plan/score selectors and primary read scopes stay unchanged. The turn contract resolves unique names and rejects duplicate labels; inventory failure cannot silently make a selected name unique.
- The new factual question gate is read-only and whole-request bounded. It requires an immediate completed prior answer for the same owner and conversation, one previous held bot under the verified setup, a matching one-target current contract, a current complete owner inventory parent chain and a coherent account-wide Paper snapshot. It filters one bot without deleting other bots from evidence. The registered cost is labelled as such, with no historical purchase/fill inference.
- The partial account renderer tries fully read plan evidence first, then the bounded inventory projection; a proven parent whose projection cannot pass postguards yields clarification instead of unverified model prose.

I ran a focused two-module source slice: 43 passed. The stale valuation reproduction above is an additional independent controller probe. Full backend/provider/live gates were not run in this review.
