# Security source review — bcdde955aa3c8408f5904c4a2fe0a27ffcd51148

## Verdict: NOT CLEARED

Two public, read-only reproductions show that the revised fixed execution amount guard can still accept an unsupported blanket ban on extra purchases. This is a source-authority defect in coaching text, not an execution-permission change. Do not treat the reported 2614 targeted passes as source clearance. This review does not assess runtime/provider or production.

## Findings

1. **P2: Independent-condition exception swallows a fixed-amount ban.** In `finn_v2_coach_source_fallback.py`, `fixed_execution_amount_scope_gap` skips the whole acquisition claim if `independent_condition` appears anywhere in the prefix before `extra`. A separate score fact earlier in the sentence can therefore excuse a later ban explicitly attributed to the fixed amount. With one saved fixed strategy amount of 10 EUR, the following returns `None` instead of `fixed_execution_amount_extended_to_total_rule`:

   `Het vaste bedrag is €10 per uitvoering. Je score ligt onder de koopgrens, maar daarom is elke extra aankoop volgens de vastebedragregel verboden.`

   The score fact does not prove a global rule from the per-execution amount. The safe exception must bind the restriction itself to the independent score condition; merely finding a score observation in the prefix is insufficient.

2. **P2: Denial exception swallows a later affirmative ban in the same clause.** The `denial.search(clause)` branch skips when the clause lacks only the narrow adversative alternatives `maar/toch/echter/but/however` or `en je`. A semicolon or comma followed by `daarom/dus` can introduce a contradictory affirmative ban and is still skipped. With the same saved strategy, both examples return `None`:

   `Het vaste bedrag is €10 per uitvoering. Dit betekent niet dat extra aankopen verboden zijn; daarom mag je geen extra aankoop doen.`

   `Het vaste bedrag is €10 per uitvoering. Dit betekent niet dat extra aankopen verboden zijn, dus je mag geen extra aankoop doen.`

   The guard needs claim-local denial binding and must inspect the later restriction separately.

## Checks and boundaries

- Confirmed clean pinned HEAD and `git diff --check`; reviewed the only changed product file and its 50-line targeted test delta.
- Ran the above pure function reproductions with the repository's public `evidence()` fixture using `/tmp/cfo-integrated-validation-venv/bin/python`. No product edits, provider, protected fixture, production, DB, or shared runtime actions.
- No auth, trade executor, or action contract changed in this delta. The defect is that unsupported financial advice can pass the factual gate and reach the user.
