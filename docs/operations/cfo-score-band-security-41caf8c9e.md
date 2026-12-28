# Security/safety source review — 41caf8c9e

Exact source: `41caf8c9e7b4bdd935bdd523827a24d222474d6c`, clean isolated worktree `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. Full batch compared with live/main `1a7b4ce0a`; full services diff SHA-256 `722cf2b72d48fbcf1766cecfc490892daf4d149b32e5b6fa95ed92c1c09d4592`. Incremental services diff against previously cleared `2a441aeba` is `59e022055887b7cd188f5165926673ebcb57b05628217147db358894bc404e70`. `git diff --check` clean. Earlier failed verdicts remain preserved.

## Result

**Not cleared: one P2 no-score-filter next-check gap.** The two measured 2a→41caf controller failures are fixed in the reviewed pure guard; this remaining gap concerns an ordinary answer that suggests a nonexistent score threshold as the next control.

### P2 — observational-check exemption can invent a threshold for a no-filter plan

`saved_score_condition_claim_gap` applies the new `check_form` exemption before its `no_filter` branch. Under a setup whose saved condition is explicitly `kind=none`, `effect=no_score_filter`, and whose score bounds are absent, I directly called the pure function and received `None` for each statement:

- `Controleer of de score minstens 61 is.`
- `Controleer bij de volgende meting of de score binnen 61–75 valt.`

These are requests to check a numeric score threshold. In an ordinary answer to a user asking what to check for that saved plan, they can make a nonexistent threshold look like a plan control. The narrow typed projection correctly says there is no filter, but not every ordinary plan answer uses that projection. Require a no-filter numeric threshold check to be handled before the observational-check exemption, while preserving truthful requests to inspect a score as market information without attributing it to the saved plan. Add a regression on the ordinary plan answer path.

## Other checks

- The prior threshold-only buy and nonnumeric positive-fit gaps remain closed in direct pure-function checks. The new negative-range logic rejects overlap with the saved inclusive band; a disjoint negative range is allowed. A hypothetical antecedent followed by a separate current-fit assertion is refused. Replayed examples such as `Bij score 61–75 valt die niet binnen je opgeslagen scorezone` and `Als de score tussen 61 en 75 ligt, voldoet hij ... en de huidige score voldoet ook` now return conflicts.
- The new observational-check parsing avoids interpreting a source time such as `22:01` as score22, and accepts a genuine request to inspect whether a current measurement satisfies a threshold. This does not change owner, pair/market, prior-read, auth, broker/order, or confirmation authority. No generic recovery route was added.
- The timestamp-sensitive bot-status regression test now sets a current or intentionally stale decision timestamp; this is a test repair, not product authorization logic.

## Evidence limits

I inspected source/tests and ran the pure score-condition function plus read-only diff checks. I did not run project tests, the provider matrix, protected QA, or production probes. Build reports636 then644 focused tests and126 final claim tests passing; those are Build evidence. The 2a development provider failures remain failed evidence, and 41caf full backend/provider/live QA are not accepted here.
