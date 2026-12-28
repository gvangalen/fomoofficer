# Independent incremental QA - LOCAL source

Exact reviewed/runtime HEAD: `f42a4ed0156ced7c6286530a14e0a2625ebd5a2b`.
Baseline: `687db9719a6f543760da03e48a6eea43669b8f6f`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.

Verdict: **NOT_ACCEPTED** for the incremental source correction. One previously reported P2 remains: an uncertainty prefix about market opening still exempts the following affirmative purchase. This is the same known case from the1fe and687 reports, not a new unbounded language-coverage demand.

## Remaining P2

Function `portfolio_cost_wording_gap`, `backend/services/finn_v2_coach_source_fallback.py`: the uncertainty pattern still allows arbitrary intervening content after `onbekend ... of`; the clause splitter does not separate the existing `want` case. Renaming the helper from a semantic-support boolean to a bounded wording-gap detector is an accurate API clarification, but does not close an already observed controller failure.

Exact retained reproduction:

> Het is onbekend of de beurs open is, want de positie is oorspronkelijk voor €10 aangeschaft.

Using the actual retained df account evidence and readonly controller question `Hoe staat mijn Paper-portefeuille ervoor?`:

- `portfolio_cost_wording_gap(...) = None`
- `_minimal_read_answer.status = completed`
- `original_retained = true`

Thus the normal downstream gates also leave the unsupported purchase statement intact. The uncertainty concerns whether the exchange is open, not whether the acquisition happened. Registered current position/cost does not prove that acquisition. No new action, order or auth breach alleged; this is a financial-history content P2.

Keep the bounded detector documentation, but do not use that limitation to waive this exact known failure. Full independent58 content review remains required; it does not retroactively close the demonstrated source regression.

## Verified Improvements

Independently exercised through BOTH helper and `_minimal_read_answer` with the same retained evidence:

- `Als deze positie nu geregistreerd staat, is deze positie voor €10 gekocht.` -> gap reason, safe recovery, original removed.
- `Als deze positie €8 waard is, is de positie oorspronkelijk voor €10 gekocht.` -> gap reason, safe recovery, original removed.
- `De positie kostte bij aanschaf €10.` -> gap reason, safe recovery.
- `De positie is destijds voor €10 verworven.` -> gap reason, safe recovery.
- `Je betaalde bij de aankoop van deze positie €10.` -> gap reason, safe recovery.
- `Als je deze positie voor €10 hebt gekocht, is €8 nu minder waard.` -> no gap, genuine hypothetical retained.

Reason for detected wording: `portfolio_position_acquisition_unverified`. Return-type rename is consistently applied at inspected controller/model/typed-recovery call sites; existing source/entity/profile/price/turn checks remain unchanged. No source-policy, owner, pair, Live, execution or confirmation expansion in this delta. New conditional grammar rejects the observed registration/value antecedents without suppressing a real hypothetical purchase.

## Validation And Limits

Existing `test_cfo_coach_fact_boundaries.py` independently executed with established validation venv, PYTHONDONTWRITEBYTECODE=1 and pytest cache disabled: **65 passed**,104 warnings, exit0. Seven explicit in-memory helper/controller probes above. No provider/HTTP/DB/protected/production call or new fixture was used.

No product/test/status edits, full backend/provider58/action run, deploy, browser, sealed data or new agent. Only this sanitized report was written. Previous localdf57/58 and live566552 NOT_ACCEPTED remain intact. No full semantic correctness, historical execution attestation or fresh content/live acceptance claimed.
