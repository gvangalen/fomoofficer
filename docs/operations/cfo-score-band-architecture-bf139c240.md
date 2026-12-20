# Read-only Architecture delta review — bf139c240c42daccc6e8b2ab5ce95214eb7aa3f2

Scope: only 88ea01edf..bf139c240 in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`, with the prior da04/88ea findings retained. No product edits, provider calls, protected QA access or production changes.

**Scoped delta verdict: cleared; no Architecture blocker found.** This is source review, not full backend/provider/live acceptance.

`ordinary_coach_recovery_subject` now keeps `(resolved_target, original_projection)` for each successful current-position parent read. Before using one projection for rendering, it still requires all resolved targets to agree, all relevant completed inventory snapshots (including linked children) to agree through `_ordinary_inventory_rows`, and all account snapshots to agree through `_account_snapshot_facts`. It then removes only the repeated active-asset, inventory and portfolio scopes from the *recovery evidence* and appends those three real rows from one already-proved original call. All other completed reads remain in the recovery evidence. The original tool trace is unchanged for audit and response provenance.

This resolves the renderer's strict singleton requirement without weakening the same-call parent resolver or choosing a fabricated row. A conflicting later inventory still blocks the early return; a changed account snapshot also blocks it. A same-pair market mismatch in another active-asset read remains rejected by the existing unscoped market check before this branch. Identical repeated calls can now render and pass coverage.

Own focused check: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py` → **152 passed**. The new controller test covers both the score-claim and acquisition-claim recovery drafts with one and two identical source calls. Full backend/provider/CI and independent live QA remain separate gates.
