# Architecture re-review — 4af97963161a9241d50b1d8be130b6f5f8147815

Read-only review of the clean 696881f07..4af979631 delta in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`, plus the already reviewed 378418f71..696881f07 changes. I inspected the FrontDoor inventory projection, same-call read executor, ordinary coach subject proof, bound bot renderer/coverage, and added regressions. No product files, production state, or protected QA fixtures were changed or read.

**Scoped source verdict: no remaining Architecture blocker found.** This is not provider, full backend, CI, or live acceptance.

- The previous inventory collision is closed: when the same-call executor has proved one current position parent, `get_saved_setup_inventory(answer_mode='explain')` now retains that parent in `turn_request`; a contradictory selected collection target returns unavailable. The new public FrontDoor test exercises the former valid call shape and verifies target 77 reaches the turn contract.
- Later parent drift now changes `position_plan_resolution` to `parent_changed` and removes the target request. The changed source row remains unavailable.
- An asset-only generic plan question cannot use an inventory limited to one quote to claim that the plan is unique across the asset. Without an explicit pair, `ordinary_coach_recovery_subject` requires an unfiltered complete inventory and compares all plans for that asset. Duplicate stored names across quotes do not act as unique IDs.
- Bound bot recovery now requires the selected setup, strategy, linked bot, and portfolio bot IDs to agree, including pair/market compatibility. The same selected ID is passed to the existing renderer and coverage check, so the typed result does not rely on an unrelated visible bot.
- Unknown appositions, corrections, quoted names and numeric score scenarios remain outside this ordinary current-plan recovery. A complete current Paper position chain can still recover a score-free DCA plan through the existing typed renderer without inventing a score threshold. Shared saved frequency/fixed-amount formatting avoids duplicate facts.

Own focused check: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py` → **119 passed** (deprecation warnings). This check covers the changed source boundaries only. The parent's full backend/provider gates and independent live QA remain separate.
