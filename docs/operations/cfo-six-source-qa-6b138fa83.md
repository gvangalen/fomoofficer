# Independent source QA: 6b138fa83

## Verdict

**NOT_ACCEPTED_SOURCE / NOT_CLEARED: one remaining P2 identity/reference-coverage defect.**

Exact clean source: `6b138fa8320ad3e18d1378c51ee7942236e0982f`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-page-reference/fomoofficer`. HEAD and clean status checked independently before/after review. Complete source/test increment from `ff71699e5338dc5dbe91be4c67095365ca0d5660` inspected; relevant six-context boundaries exercised with unchanged local synthetic fixtures. No product/test edits by QA.

## P2: unrestricted question tails still authorize an explicitly named subject as the page bot

Locations: `backend/fomoofficer-backend/backend/services/finn_v2_responses_front_door.py:2218` and `:2220`; related physical-page question tail near `:2179`. These accept `question-word + arbitrary text` after a comma, without proving that the text preserves the unnamed page subject. The typed reporting payload at `:2199` correctly fixes the previous report-sentence probes, but is not applied to these other accepted tails. Consumers include `_workspace_bot_plan_selector`, `_refers_to_open_bot` and the existing minimal-answer wrapper.

### Exact independent full-controller questions

1. `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Mijn BTC-bot, waarom heet hij rustr?`
2. `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Mijn BTC-bot is actief, waarom heet hij rustr?`

`rustr` is not a known bot name in the synthetic owner fixture. Both complete questions return `True` from `_page_bot_reference_is_unqualified`, `False` from `_has_explicit_bot_name`, and `{'bot_id': 129}` from the actual owner-scoped page selector. The real FrontDoor executes the selected-bot read, then the real minimal controller delivers `clarification_required / workspace_bot_pair_unverified` and this full identical text:

```text
Ik kan deze afzonderlijke bronfeiten wel bevestigen:
Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
Paper bot 129: laatste opgeslagen besluit ‘hold’ zonder bevestigd handelspaar van 2026-12-18 14:12:22 CET.
De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
Het genoemde scorepaar bewijst niet welk handelspaar bot 129 gebruikt. Wil je eerst de vaste markt en de benchmarkkoppeling van bot 129 laten controleren?
```

Expected: the supplied name/naming question needs normal owner resolution or a directed name clarification, not automatic inheritance of page129 and a benchmark-link question that ignores the name. Independently proved EUR facts may remain separate. The actual clarification status does not cure wrong subject/next-question attribution. This finding does not allege foreign-owner exposure or execution.

The structural issue is affirmative coverage, not an expectation that arbitrary Dutch must be understood: an unparsed question tail is currently treated as sufficient authority for page selection. If it is outside the positively supported unnamed-reference grammar, it should remain with the ordinary resolver rather than receive page authority. Preserve the existing source, partial, pair, valuation and action boundaries.

### Reproduction

Use the existing public synthetic module `backend.tests.test_cfo_live_partial_context_regressions`. Within `pytest.MonkeyPatch.context`, replace only module constant `B18` with either full question and wrap the test module's `_minimal_read_answer` to capture its real return. Invoke `test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot(mp, 'supported')`. Both calls complete all supported-case assertions, including one selected-bot read and no operation/action calls. Their success exposes the missing negative; it is not acceptance of these new questions.

No product function return or selection/guard implementation was patched. The fixture uses its existing in-memory FakeResponses, owner stub and selector-specific reads. No real provider, persistence or database operation was performed.

## Completed checks and closed findings

- Seven-module independent run: **1,460 passed, 326 warnings, 55.02s, exit0**, no skips/fails. Modules: `test_cfo_live_partial_context_regressions`, `test_cfo_partial_context_boundaries`, `test_cfo_account_and_score_read_scope`, `test_finn_plan_design_context`, `test_finn_v2_source_moment_partial`, `test_finn_guided_read_recovery`, `test_finn_v2_responses_tool_runtime`.
- Separate original `test_finn_cfo_read_context`: **28 passed, 32 warnings, 0.97s, exit0**. Combined independently executed count: 1,488 passing tests, not a full-backend gate.
- Both exact ff716 naming-report counterexamples now make the reference helper false and the actual page selector return None. The supported-fixture positive precondition stops before FrontDoor for those blocked probes; this assertion was not recorded as a product failure or claimed as a completed negative controller probe. The newly delivered full-chain `reported_label_unknown` / `reported_reverse_label_unknown` tests independently pass in the suite.
- Existing original assertions are unchanged in the increment. Added two negative parameter cases; no threshold/assertion relaxation found. The ordinary physical-page and deictic-plan compatibility changes are exercised by the original runtime/read-context modules, now green in QA's run.
- Foreign owner, explicit other asset, missing/partial selected reads, once-per-turn supplemental read, and no-action assertions pass. This does not independently attest production auth or persisted state.
- Repeated bot valuation unavailable/partial/stale with account availability deliberately true: all remain clarification-required, refuse certified EUR8 value and preserve registered EUR10 separately. Prior valuation protection remains intact in these probes.
- Independently compared matrix with deployed baseline `2157f7841401af9aa50a8ddd0498a46260ebf75c`: first39 journeys and every non-journey policy/rubric field are deep-equal. Current45-journey/84-turn scope retained.

## Evidence and bounds

Both pytest commands used `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` and existing module paths under `backend/fomoofficer-backend/backend/tests/`.

- Seven-module log: `/tmp/cfo-six-source-qa-6b138-focused.log`, SHA256 `63ba9d8eecb11efa2b54a5f237cf2f7b630e673b5952303dbf6c67e10914b9c8`.
- Read-context log: `/tmp/cfo-six-source-qa-6b138-read-context.log`, SHA256 `6e322bfc890a67809f6605207ab744fa94b94b95dee3a98cd4a36f56be1ab828`.
- Current regression-file SHA256 `0b018979f9f59fdc21fc44c3b03b94b6350f5b3e982fda4f294388b9733218bc`.

This is bounded local source/controller review, not provider84 content, full backend, canonical worker, browser, production/protected fixture, auth/transport, persisted conversation or cursor acceptance. No business mutations, real provider calls or protected/production access by QA. Previous failed reports remain unchanged; B34 remains UNVERIFIED. Fresh full runtime gates and a later exact-SHA live assignment remain separate requirements.
