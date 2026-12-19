# Architecture review — 7315a56f0fd288b0a600fe222ed0a8ea135198a5

Read-only review of the incremental delta from `57fceb43d6d3d471f9b5cb95b8c23a7f5d701a0c` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. No provider, production, or protected fixture checks.

## Blocker: a missing bot in a later portfolio read does not invalidate “current position”

The new filtered-inventory branch collects only matching bot rows from completed Paper portfolio reads, then checks that the collected rows are identical. If an earlier completed portfolio read contains bot 31 with a positive position and a later completed Paper portfolio read omits bot 31, the collected list still contains the earlier row and passes. The answer can therefore state `In je huidige Paper-portefeuille staat ...` even though the later owner read no longer shows that position. Require the exact positive bot row to be present and coherent in every relevant completed Paper portfolio snapshot, or select a single authoritative latest read under an explicit freshness rule. Add a negative with the later bot omitted, alongside the existing conflicting-row negative.

## Other boundaries

The revised behavior correctly treats a timeframe-filtered, complete inventory as a limited view and does not infer a historical setup for the saved Paper decision. It requires an exact positive requested pair, one bound Paper decision, positive integer bot/setup/strategy IDs, positive position quantity, matching asset/quote/market when supplied, and bounded name/reason/timestamps. The separate decision wording explicitly says that neither execution nor historical parent linkage is proved. The parent's focused run reports 486 passes, and the retained provider answer replay is development evidence. The 57f independent 57/58 NOT_ACCEPTED result remains until this blocker and fresh full gates/live QA are complete.
