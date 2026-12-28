# Independent source QA: ff71699e5

## Verdict

**NOT_ACCEPTED_SOURCE / NOT_CLEARED: one remaining P2.**

Exact source `ff71699e5338dc5dbe91be4c67095365ca0d5660`, worktree `/Users/gvangalen/.codex/worktrees/cfo-known-context-reference-coverage/fomoofficer`. HEAD and clean status independently checked before and after the review. Reviewed the complete source/test increment from `0aa9cd8dda643de8968e7ae52b30329bda3c5497`, with the previous valuation/partial/owner boundaries exercised again. No product or test changes by QA.

## P2: reported naming still qualifies as an unnamed page reference

Source locations: `backend/fomoofficer-backend/backend/services/finn_v2_responses_front_door.py:2188` (`unresolved_report_identity`) and `:2208` (report-clause acceptance), consumed by `_workspace_bot_plan_selector:2097`, `_refers_to_open_bot`, and the minimal-answer wrapper `backend/fomoofficer-backend/backend/services/finn_v2_run_service.py:2127`.

Counting every `bot` token closes the previous uncovered-noun cases. However, the report branch still accepts arbitrary text after a recognized reporting verb unless a short denial list or an `is/was/ist` identity pattern matches. A reported name expressed as `wordt genoemd` or `genoemd wordt` has neither an extra bot token nor that copula. It therefore supplies no affirmative proof of an unnamed subject, but nevertheless inherits page bot 129.

### Exact questions

1. `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Mijn BTC-bot zegt dat hij rustr wordt genoemd.`
2. `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Mijn BTC-bot zegt dat hij rustr genoemd wordt.`

These are synthetic owned-data probes; `rustr` is not a known bot in the owner fixture. For both questions:

- `_page_bot_reference_is_unqualified` actually returns `True`.
- `_has_explicit_bot_name` actually returns `False`.
- The real owner-scoped page selector returns `{'bot_id': 129}`.
- The real FrontDoor performs its selected-bot read, and the real minimal controller returns `clarification_required / workspace_bot_pair_unverified`.
- The complete visible answer is identical for both:

```text
Ik kan deze afzonderlijke bronfeiten wel bevestigen:
Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
Paper bot 129: laatste opgeslagen besluit ‘hold’ zonder bevestigd handelspaar van 2026-12-18 14:12:22 CET.
De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
Het genoemde scorepaar bewijst niet welk handelspaar bot 129 gebruikt. Wil je eerst de vaste markt en de benchmarkkoppeling van bot 129 laten controleren?
```

Expected: leave the independently verified EUR facts separate, but resolve or clarify the explicitly supplied name instead of attributing the request and next question to page bot 129. The incomplete status protects the pair relationship but does not correct the requested bot identity. This is a wrong-subject finding, not a foreign-owner access or execution finding.

### Reproduction method

Using the existing public synthetic module `backend.tests.test_cfo_live_partial_context_regressions`, temporarily replace only module constant `B18` with each exact question in a `pytest.MonkeyPatch.context`. Wrap the test module's `_minimal_read_answer` to capture its real return, then invoke `test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot(mp, 'supported')`. Both calls complete their original supported-case assertions. Those assertions expect page selection, so success demonstrates the missing negative, not acceptance of these questions.

No product function return, actual guard result, read-selector logic or model behavior was overridden. The existing fixture provides an in-memory FakeResponses client, synthetic owner repository and selector-specific read data; no real provider or DB is involved. The captured answer and the selector result above are from the complete FrontDoor-to-minimal path, not merely a helper probe.

Required boundary: only a positively proved simple page reference should authorize this supplemental bot read. Unconsumed reported identity/naming should remain with normal owner resolution or a directed clarification. Merely extending the absent-name-word checks does not prove that the reporting clause is identity-free. Preserve the current source, exact-pair, owner, valuation, partial-status and no-action safeguards.

## Checks and closed findings

- Independent six-module run: **229 passed, 104 warnings, 18.38s, exit 0**, no skips/failures. Modules: `test_cfo_live_partial_context_regressions.py`, `test_cfo_partial_context_boundaries.py`, `test_cfo_account_and_score_read_scope.py`, `test_finn_plan_design_context.py`, `test_finn_v2_source_moment_partial.py`, `test_finn_guided_read_recovery.py` under `backend/fomoofficer-backend/backend/tests/`.
- The three exact 0aa questions now return false from the reference helper and no page selector: base B18 plus `Het gaat om bot onbekenderobot.`, `Ik vraag naar bot onbekenderobot.`, or `Mijn BTC-bot zegt dat hij onbekenderobot is.` The positive-fixture precondition stops before FrontDoor when it expects page129; that assertion was not treated as a product failure or as a completed negative controller probe. The delivered full-chain bare/definite/compound/reported-name negatives separately pass in the suite.
- The new full-chain reported-state positive (`Mijn BTC-bot zegt dat hij actief is.`) passes; missing/partial selected reads, foreign owner, explicit other asset, one supplemental read per turn and no-action assertions remain green. No assertions were weakened in the reviewed increment; the positive `reported_state` case explicitly joins the supported-case assertions.
- Independently repeated bot valuation statuses unavailable/partial/stale while account availability remains true: each retains registered EUR10 cost, refuses verified EUR8 value and remains clarification-required. Prior child-valuation protection is intact in these probes.
- Previous nine `valuation_available=True` fixture additions are unchanged. They populate the producer's separate typed availability field for already-available rows and do not alter original assertions.
- Independently deep-compared matrix with deployed baseline `2157f7841401af9aa50a8ddd0498a46260ebf75c`: first39 journeys and all non-journey policy/rubric fields are equal. Current45-journey/84-turn scope is retained. No score threshold/case removal found.

## Evidence and limits

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with the six module paths above. Log `/tmp/cfo-six-source-qa-ff716-focused.log`, SHA256 `0b0a0a8f7ed114beb595387b93309306a05fcdfb34eec91b3525b25dc3877bfc`.

Current regression file SHA256 `9e0ffec0d9dbf2d501453dc082f35906d3f0535eaa3ff61180b0cd60f29027da`.

This verdict is scoped to local source/controller evidence. No full backend, provider84, canonical worker, browser, production/protected fixture, auth/transport, persisted conversation or cursor acceptance was performed or inferred. No business mutations or real provider calls by QA. Previous failed reports remain unchanged; B34 remains UNVERIFIED. Passing test counts are not a substitute for the missing identity proof or fresh complete runtime gates.
