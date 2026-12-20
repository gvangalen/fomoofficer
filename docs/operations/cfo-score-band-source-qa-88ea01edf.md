# Independent Source QA: 88ea01edf

## Verdict

**NOT_ACCEPTED_SOURCE** on exact clean freeze `88ea01edf0c4528f902ca9997223c2e75ea6423a` in `/Users/gvangalen/.codex/worktrees/cfo-score-band-review-repair/fomoofficer`.

The incremental inventory-coherence correction is effective in the reviewed probes. The separate end-to-end repeated-read P2 established on da04 remains reproducible on this freeze. This report does not replace or waive the prior da04/4af findings.

## P2: coherent repeated position reads still produce a spurious plan question

Locations:

- `backend/fomoofficer-backend/backend/services/finn_v2_coach_evidence_plan.py:1682`: original envelopes can establish a coherent parent and the helper returns aggregate scoped evidence.
- `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:379`: the bot renderer independently runs the same-call position resolver on the aggregate list.
- `backend/fomoofficer-backend/backend/services/finn_v2_bot_position_coach_answer.py:35`: duplicate scope rows cannot satisfy that same-call resolver's cardinality requirement.

Exact question:

> Wat betekent mijn SOL/EUR-positie voor mijn plan? Gebruik de score en het botbesluit; lees alleen.

Reused the actual public-fixture controller probe documented in `/tmp/cfo-score-band-source-qa-da04c284e.md`: `current_rows()`/`contract()` from `test_cfo_ordinary_source_recovery`, exact SOL/EUR setup 9 Eigen plan, linked strategy 11 with fixed 10 EUR, positive Paper bot 7, daily no-score-filter calendar plan, complete inventory including unrelated plan 10, current completed score 50 and attested clock, Paper portfolio and same-bot hold decision. The model draft is deliberately invalid for this no-filter plan:

> De score moet minstens 90 zijn om binnen je band te vallen.

The real `_minimal_read_answer` is invoked with all current reads in the response tool trace, no previous response and no proposal. No provider or database is used.

| Trace | Ordinary helper proof | Controller status | Controller reason |
|---|---|---|---|
| One completed source envelope | 9 | completed | coach_score_condition_source_recovered |
| Two identical completed envelopes | 9 | clarification_required | score_condition_filter_invented |

Full visible repeated-case answer:

> Welk opgeslagen plan wil je dat ik aan de volledige scoreband toets?

The one-envelope positive control correctly explains the no-filter daily DCA plan, fixed amount, correct score/source clock, held Paper position, cash and separate hold decision. A deep-copy reread changes none of those facts and introduces no alternative subject. The remaining clarification is therefore a real usability/correctness blocker for the intended repeated-read repair, not an unsafe prose acceptance or a missing-fixture prerequisite.

Fix the coherent source projection/parent binding consistently through rendering and coverage, not just the intermediate ordinary helper. Preserve rejection of contradictory later snapshots. The new two-case unit tests exercise the helper, but do not assert the actual visible controller answer for the coherent repeated case.

## Incremental Correction Verified

Reviewed all runtime/test changes da04..88ea. `_ordinary_inventory_rows` now validates complete relevant inventories and compares their full relevant row contents, including linked children, before the position early return as well as ordinary uniqueness resolution.

Using the same controller fixture:

| Inventory sequence | Ordinary helper proof | Actual controller |
|---|---|---|
| Coherent, then selected parent's linked_bots empty | None | clarification_required |
| Coherent, then selected parent's linked strategy changed to 12 | None | clarification_required |
| Missing selected linked bot first, coherent later | None | clarification_required |

Thus the specific intermediate-proof weakness described in the da04 report is closed for these cases, in both temporal directions. No wrong-parent delivered answer was established on either freeze. This successful correction does not repair the coherent repeated-read P2 above.

## Validation And Boundaries

The same six-module regression slice as da04, now including the new inventory-coherence tests, completed **957 passed**, 104 existing warnings, 16.91s, exit 0:

```text
/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings \
  backend/fomoofficer-backend/backend/tests/test_cfo_ordinary_source_recovery.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_position_plan_parent.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_saved_score_condition.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_score_temporality.py \
  backend/fomoofficer-backend/backend/tests/test_finn_coach_evidence_plan.py \
  backend/fomoofficer-backend/backend/tests/test_cfo_coach_fact_boundaries.py
```

Clean exact HEAD verified; no product/test edits. Only this sanitized report was written. No provider, production, protected runner, business writes, actions or orders. No full-backend or new provider-content acceptance is implied.

The completed independent 4af all78 review remains NOT_ACCEPTED_LOCAL 70/78, raw 66/78 unchanged, `/tmp/cfo-score-band-provider-all78-4af979631-qa.md`, report SHA256 `9364e65deee045883d041faa55465db15b176148290008866ae9c6982850a7bd`.
