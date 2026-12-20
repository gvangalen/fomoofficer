# Architecture diagnosis: saved score-band advice

## Scope

Read-only inspection of the application source currently matching the `1a7b4ce0a` candidate (docs-only worktree HEAD `6c649c1a46b57ef7180049bda4e4e576c50fafa6`). Official live QA was still running; the AAPL follow-up was a candidate P2, not a final verdict when this note was written. No source edits, production or protected data, provider calls, or fixture mutations.

## Why the candidate sentence can pass

The saved AAPL score band is 61–75 and the read score is 36.7. The statement “pas bij 61 of hoger valt die binnen je opgeslagen zone” is false: 76 is above the upper bound. `complete_personal_plan_next_check` in `finn_v2_coach_evidence_plan.py` checks that the model names the selected plan, current score and relevant **lower** boundary in a plan-check sentence. For a score below 61 it can return model prose unchanged after finding “61” and a lower-bound check. `coach_answer_gap` checks that topics and a next step are present. Neither proves that a *sufficiency* claim describes the full saved interval. Existing source-bound renderers can already state the full 61–75 interval correctly.

## Smallest structural correction

Use the existing saved-plan evidence/answer boundary, not a new advisory route. Add one shared, asset-agnostic score-condition fact/check near `_saved_score_bound`, `verified_coach_benchmark` and `complete_personal_plan_next_check` in `finn_v2_coach_evidence_plan.py`. Feed it only the uniquely selected owner setup and completed exact asset/quote/market score read, using the existing selected-setup/parent and turn-contract checks. Call the same check before `complete_personal_plan_next_check` keeps model prose and before final coach-source acceptance in `_minimal_read_answer`/`coach_source_coverage_gap`. Keep local imports if needed to avoid the existing evidence-plan/source-fallback import cycle.

Distinguish a **necessary** check (“controleer of de score minstens 61 bereikt”) from a **sufficient** eligibility assertion (“vanaf 61 is hij binnen de koopzone / kan ik kopen”). For a stored inclusive 61–75 filter, a sufficient statement must preserve both `score >= 61` and `score <= 75`, or state the complete interval. Check every relevant clause; a correct “61–75” elsewhere cannot wash out a contradictory “61 of hoger is genoeg.” If a claim cannot be parsed/bound confidently, replace the whole unsafe model answer with the existing source-bound plan renderer and run normal source/entity/price/turn verification again. Do not append a disclaimer to false prose. A typed answer should say 36.7 is below the stored zone, both boundaries of the zone, and one concrete next check; it should not imply a trade is authorized merely by the score.

The rule needs four source states: two-sided inclusive range, lower-only, upper-only, and no score filter. Lower-only permits “at least 61” as the score condition; upper-only permits “at most 75.” No-filter must never invent a numeric entry requirement. If the present source renderer supports only two-sided bands, extend that same renderer for the other states before using it as a universal recovery. Smart DCA's score zones choose contribution percentages and have different semantics; keep them on the existing Smart DCA contract rather than treating a percentage zone as a binary entry gate. The source observation date remains separate from score eligibility.

## Meaningful regressions

- AAPL-like, then crypto/ETF variants with exact owner setup and pair: score 36.7, saved 61–75. “At 61 or higher it is inside” fails; “61 through 75 inclusive” passes. Verify equality at 61 and 75, rejection at 60.999 and 75.001.
- Contradictory answer: first says 61–75, later says 61+ always suffices. Reject/recover the whole answer. “Check whether 61 is reached” remains a valid necessary next check.
- Hypothetical future score 61 or 76 must not be reported as a current score or current filled order. An actual source score of 76 is above the upper bound even though it passed the lower bound.
- Lower-only, upper-only and no-filter plans have distinct typed outcomes; invalid, missing, crossed or nonnumeric bounds do not become a fabricated interval.
- Named plan, excluded plan, two same-asset setups, sibling pair/market and wrong bot-parent cases cannot borrow another saved band's boundaries. A score-only source with no unambiguous setup cannot establish plan fit.
- NL, EN and DE eligibility wording and negation/conditional variants should be checked. Smart DCA zone/amount explanations remain on their separate amount curve; no binary buy permission is inferred.

This is a diagnosis and design recommendation. It does not change the immutable QA candidate or preempt the full QA verdict.
