# Architecture review — 0db94ae728098e77a3275f24672c0bf5db4d783f

Read-only review of the clean application delta from bf6b0f4ccb829c6a4c4315fdaaf062d3efc68f45 in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`. **No scoped Architecture blocker found.** This is source review, not provider or live acceptance; the prior bf6 provider verdict remains separate.

The new branch in `finn_v2_run_service.py` invokes the existing source-bound selected-setup recovery only after a score-condition failure, for read/evaluate requests without financial execution intent and with no coach evidence plan. It uses typed current evidence and discards the rejected model text. The existing recovered-answer source, entity, profile, price and turn-contract checks still run.

`render_selected_setup_read_recovery` now requires a completed, complete, unfiltered owner inventory whose count matches the entries, and a single canonical-name match to the positive contract setup ID. Every such inventory must agree, and any later complete inventory projection with that name must also point to the same ID. The renderer still checks the exact literal reply, current active setup, linked strategy, asset, pair and market. This closes my earlier duplicate-name reproduction. The local bf6 public exchange had a completed unfiltered inventory with two setups and one contract target, so the new proof shape is compatible with that observed route. Missing, filtered and duplicate-name cases fail in the full controller tests.

The additional `bron(nen)/meting(en)/waarneming(en)` score pointer terms are normalized only after an established score subject and then enter the existing currentness/source-time guard. Named quote/report/account subjects still reset that pointer. No score eligibility, age or source policy changed.

I ran a focused selected-name/score-temporality slice: 9 passed. The full backend/provider gates were not run as part of this review.
