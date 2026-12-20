# Independent Source QA: 4afdf270d

## Verdict

**NOT_ACCEPTED_SOURCE** on exact clean freeze `4afdf270dc97fe6b0e44b6579ee020f806d16334`, `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`.

One delivered selector/continuation P2 remains in the new sole-account-plan fallback: an extra unknown correction or negated plan reference can be ignored while the helper selects the existing parent and the controller directs further reads for that parent. The new nominal-inspection and score-membership intent tests pass; no unsafe OR-based answer was established in the complete-controller probes.

Prior0db ALL78 verdict remains NOT_ACCEPTED_LOCAL: content75/78, joint74/78, raw69/78. Original artifact/report are unchanged. This source review is not new provider78, full-backend, worker, production or release acceptance.

## P2: Sole-Plan Fallback Does Not Consume Extra Selection Clauses

Location: `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py`, new `_sole_paper_inventory_plan` around1396 and its account-rendering/coverage callers. The helper validates sources carefully, but its question boundary only examines what follows each occurrence of `handelsplan|plan|setup|strategie|bot`. It does not consume every clause or resolve a corrective label elsewhere. `_ALTERNATIVE_PLAN` plus a noun-tail check is not positive proof that the user requests the sole existing parent.

Exact full-controller probe question:

> Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Ik bedoel Groei.

Public in-memory fixture, identical source shape to the new positive account test:

- `selected_choice_evidence()` from `test_cfo_coach_fact_boundaries`, retaining only profile, Paper portfolio and saved setup inventory;
- complete unfiltered owner inventory contains only setup9 `Eigen plan`, SOL/EUR, band90-100;
- inventory linked bot7/strategy11, non-Live; portfolio's sole bot has that same positive typed parent/strategy/quote identity;
- no current score or decision read;
- linked children populated exactly as the new positive unit test;
- generic draft: `Je Paper-portefeuille is €248,00 waard, met €240,00 kas en €8,00 huidige positiewaarde bij €10,00 kostprijs. Je profiel is conservatief. De verdeling is vooral in kas. Toets de voorwaarden aan je profiel. Welk plan wil je bekijken?`
- actual `_minimal_read_answer`, no prior response/proposal, nl locale, current trace and no turn contract.

Observed:

```text
_sole_paper_inventory_plan: Eigen plan
controller status: completed
controller reason: None
existing parent selected in answer: True
```

Full observed output:

> Je Paper-portefeuille is €248,00 waard: €240,00 kas en €8,00 huidige positiewaarde. De kostprijs van die posities is €10,00.
> De Paper-portefeuille is uitgelezen op 2026-12-18 14:22:22 CET.
> Je opgeslagen portefeuilledoel is "Een beperkte actieve positie en een ruime kasbuffer.".
> Je opgeslagen profiel noemt swing trader, conservatief.
> Je Paper-verdeling ligt nu vooral in kas, tegenover minder geld in open posities.
> Je gelezen planinventaris bevat één plan: "Eigen plan" voor SOL/EUR, met opgeslagen scoreband 90–100; dit is gekoppeld aan je Paper-bot.
> Voor dit plan ontbreken in deze uitlezing de actuele score en het botbesluit; de planinventaris bewijst nog niet of de voorwaarden nu vervuld zijn.
> Volgende controle: lees voor SOL/EUR de nieuwste score en het besluit van deze Paper-bot, en toets die aan de opgeslagen voorwaarden en je voorkeuren. Wil je dat plan nu verder bekijken?

The named inventory facts are true; the failure is that the user's explicit correction to `Groei` is not acknowledged or resolved, while the response makes Eigen plan the subject of its directed next read. It does not ask whether Groei refers to that plan or explain the missing requested identity. The helper's own comment says extra named/ID references belong to the normal resolver; this route bypasses that boundary.

Independently confirmed same helper/controller behavior for:

- `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Het heet Groei.`
- `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Gebruik daarvoor Groei.`
- `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Niet dit plan.`

Controls:

- The unqualified generic account question correctly selects Eigen plan and offers its precise missing-source read.
- Adding `Ik bedoel plan Groei.` or `Ik bedoel bot 999.` correctly prevents selection. The existing negative tests cover these explicit noun-tail forms, not the equivalent standalone correction or negation clauses above.

Expected repair boundary: prove the entire supported generic account-to-plan request, or defer unresolved/corrective/excluded subjects to the existing resolver. Preserve truthful account/profile facts without silently making the sole parent the requested plan. Reuse an affirmative whole-request boundary rather than adding a few more label-tail denywords. No inventory/owner/source guard relaxation is requested.

## Other Delta Assessment

### Nominal Inspection Clauses

The new bounded full-band nominal forms are accepted as inspection, not current numeric fit. Independent pure controls using band61-75/current36:

- `Voor je AAPL/USD-plan is de eerste controle of de benchmarkscore binnen de opgeslagen band61-75 valt.`: no gap.
- `De volgende controle is of de benchmarkscore binnen61-75 valt.`: no gap.
- Appending `De huidige score voldoet nu aan je scorevoorwaarde.` still yields current-fit conflict.
- Appending `Vanaf61 valt de score binnen je opgeslagen koopzone.` still yields interval conflict.
- `... binnen61-75 of vanaf61 ligt` still yields disjunction_unverified.

Exploratory point-OR controls were distinguished from interval sufficiency:61or75 are both valid endpoints, so they are not themselves a bad sufficiency premise. The pure helper also did not diagnose61or76/60or75 conditional tails; full-controller probes with otherwise valid current plan evidence discarded those sentences, including the valid-endpoint control. No delivered unsafe OR answer was established; a helper gap is not promoted to a full-chain blocker here.

### Shared Membership Read Intent

The shared cue now recognizes current score/benchmark membership formulations and the tests verify that an immediate verified selected subject requests fresh active-setup and score reads. Read-only false stays negative. This is a source/read-plan correction, not proof of new runtime78 coverage; the previous SPY coverage failure must remain red until actually rerun.

### Partial Account Source Truth

The new attributed plan facts require one coherent complete unfiltered inventory and one exact typed Paper parent/strategy/bot/catalog chain. Missing score/decision claims are limited to this read and the helper does not borrow DB oracle50/hold. That is a useful correction. The P2 is question-subject eligibility, not fabricated inventory facts or an observed owner leak. Existing full current-plan rendering remains preferred when available.

## Validation

Reviewed fullf885..4afdf runtime/test delta. Same six-module command finished **1025 passed**,104 existing warnings,19.32s,exit0:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_saved_score_condition.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py \
  backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py
```

The added explicit named/ID negatives pass but miss the demonstrated equivalent correction clauses. No product/test changes by QA, no provider/database/business fixtures/production/protected runner/actions/orders. Clean exact requested HEAD verified; only this sanitized report was written. Fresh full backend/provider78/worker/live acceptance remains separate and is not issued.
