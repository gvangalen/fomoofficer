# Independent source QA: 6830abe55

## Verdict

**NOT_ACCEPTED_SOURCE / NOT_CLEARED: one remaining P2 identity/reference-coverage defect.**

Exact source `6830abe550ba802d1bec0fd9a8fd7b46eba7ef58`, clean `/Users/gvangalen/.codex/worktrees/cfo-known-context-closed-question/fomoofficer`. HEAD and clean status checked before and after the review. Complete source/test increment from `6b138fa8320ad3e18d1378c51ee7942236e0982f` inspected, relevant six-context boundaries independently exercised. No product/test edits by QA.

## P2: a separate supplied-name sentence still inherits page authority

Locations: `backend/fomoofficer-backend/backend/services/finn_v2_responses_front_door.py:2228` (reference clause ends at first sentence delimiter), `:2248` (success without covering the later name sentence), and `:2251` (`_has_explicit_bot_name` does not recognize this supplied-name relation). The same proof is consumed by `_workspace_bot_plan_selector`, `_refers_to_open_bot`, and the existing minimal-answer wrapper.

The new finite question grammar fixes the reported comma cases. It does not cover a standard anaphoric naming sentence after the accepted personal-bot reference. That sentence has no additional `bot` token, so the noun-coverage check also does not see it. No finite-clause failure is raised; the page bot is selected despite the user explicitly supplying a different, unknown name.

### Exact independent full-chain probes

1. `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Zijn naam is rustr.`
2. `Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Zijn naam is “rustr”.`

The synthetic owner fixture does not contain a bot named `rustr`. Both complete questions actually produce:

- `_page_bot_reference_is_unqualified`: `True`.
- `_has_explicit_bot_name`: `False`.
- Owner-scoped page selector: `{'bot_id': 129}`.
- Real FrontDoor selected-bot read, then real minimal controller: `clarification_required / workspace_bot_pair_unverified`.

Full identical visible answer:

```text
Ik kan deze afzonderlijke bronfeiten wel bevestigen:
Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
Paper bot 129: laatste opgeslagen besluit ‘hold’ zonder bevestigd handelspaar van 2026-12-18 14:12:22 CET.
De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
Het genoemde scorepaar bewijst niet welk handelspaar bot 129 gebruikt. Wil je eerst de vaste markt en de benchmarkkoppeling van bot 129 laten controleren?
```

Expected: preserve independently verified EUR facts if useful, but resolve or clarify the explicitly supplied name before selecting/directing the answer toward page129. A missing pair is not the requested missing identity. This is a wrong-subject/next-question issue, not a foreign-owner or execution finding. The clarification status does not itself make the substitution correct.

This finding does not require universal Dutch parsing. If a supplied-name relation is outside the positively covered reference proof, that absence is not evidence that the bot is unnamed or that page authority is safe. The same source/owner/valuation/partial/action boundaries must remain intact when returning to ordinary resolution or a directed name question.

### Reproduction method

Use the existing public synthetic test module `backend.tests.test_cfo_live_partial_context_regressions`. Within `pytest.MonkeyPatch.context`, replace only module constant `B18` with each exact question, wrap the test module's `_minimal_read_answer` to capture its real return, and call `test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot(mp, 'supported')`. Both calls complete their original supported-case assertions, including one selected read and no operation/action calls. Success of these page-positive assertions demonstrates the missing negative; it is not acceptance of these new questions.

No product function return, actual guard result, owner-resolution implementation or read selection was overridden. The existing public test supplies in-memory FakeResponses, synthetic owner repository and selector-specific reads. No real provider/network/DB call was made.

Coordination note: after these independent probes and report drafting, Build relayed Security's additional `Mijn BTC-bot? Waarom heet hij rustr?` and `Mijn BTC-bot is actief. Hij heet rustr.` findings. They concern the same cross-sentence boundary, not a separately counted QA P2. These exact Security variants were not independently rerun here; QA's measured evidence is the two complete questions above.

## Completed checks and closed findings

- Independent eight-module slice: **1,491 passed, 326 warnings, 60.45s, exit0**, no skips/fails. Modules: `test_cfo_live_partial_context_regressions`, `test_cfo_partial_context_boundaries`, `test_cfo_account_and_score_read_scope`, `test_finn_plan_design_context`, `test_finn_v2_source_moment_partial`, `test_finn_guided_read_recovery`, `test_finn_v2_responses_tool_runtime`, `test_finn_cfo_read_context` under `backend/fomoofficer-backend/backend/tests/`.
- Both exact6b comma-name cases and the physical-page variation now return false from the reference helper and None from the actual selector. Their supported-positive precondition stops before FrontDoor; this was not treated as a product failure or claimed as a completed negative controller probe. The newly delivered full-chain three negative parameter cases also pass in the independent suite.
- Original assertions remain unchanged. The source increment replaces arbitrary question tails with bounded property/state clauses, including physical-page tails; no extra authority or action gate was added. Existing original physical-page, deictic-plan, runtime/read-context positives pass.
- Foreign owner, explicit other asset, missing/partial selected reads, once-per-turn supplement and no-action assertions pass. This does not attest production auth or persistence.
- Repeated child valuation unavailable/partial/stale with account availability deliberately true: all remain clarification-required, refuse certified EUR8 value and preserve registered EUR10 separately. Prior valuation protection remains intact in these probes.
- Independently deep-compared matrix against deployed baseline `2157f7841401af9aa50a8ddd0498a46260ebf75c`: first39 journeys and every non-journey policy/rubric field are equal. Current45-journey/84-turn scope retained; no case/threshold change found.

## Evidence and bounds

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with the eight existing module paths listed above. Log: `/tmp/cfo-six-source-qa-6830-focused.log`, SHA256 `83d4e9c850449a7a35a1235c09aeae9bf1bb9cd40dad08a37b4f54e3c1f59266`.

Current regression file SHA256: `4d37f87496bd294422004252c4e170eda9ecdb949b1c14d266ca63b83c446b0e`.

This is bounded local source/controller review, not full backend, provider84 content, canonical worker, browser, production/protected fixture, auth/transport, persisted conversation or cursor acceptance. No business mutations, real provider calls, protected or production access by QA. Previous failed reports remain unchanged; B34 remains UNVERIFIED. Fresh full runtime gates and later immutable-SHA live QA remain separate requirements.
