# Independent QA: six-context source correction 0aa9cd8dd

## Verdict

**NOT_ACCEPTED_SOURCE / NOT_CLEARED: one remaining P2 identity-selection defect.**

Reviewed exact clean source `0aa9cd8dda643de8968e7ae52b30329bda3c5497` in `/Users/gvangalen/.codex/worktrees/cfo-known-context-name-proof/fomoofficer`, increment from `1ea2aff86fb3db758645a94e47a609af30344217`. HEAD and clean worktree confirmed before and after checks. No product or test files changed by QA.

## P2: explicit unknown target outside a personal-reference clause still inherits the page bot

Locations: `backend/fomoofficer-backend/backend/services/finn_v2_responses_front_door.py:2156` (`_page_bot_reference_is_unqualified`), its report-clause wildcard and final success return; `_has_explicit_bot_name` immediately below; consumer `_workspace_bot_plan_selector:2097`. The same insufficient proof is accepted by the minimal-answer wrapper in `finn_v2_run_service.py:2127`.

The new helper checks suffixes only for personal/deictic `... bot` references. A later plain `bot <lowercase-name>` reference is not included in that set, and the explicit-name detector recognizes an unmarked bare name only if it starts uppercase. Separately, report clauses still consume arbitrary residual text. Consequently a clear unknown target can remain unconsumed while page 129 supplies the selected decision and next question. This is not a foreign-owner access finding: the synthetic page bot is owned, but it is the wrong requested subject.

### Exact independent full-chain probes

Base question in all three cases:

> Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.

Append exactly one of these sentences:

1. `Het gaat om bot onbekenderobot.`
2. `Ik vraag naar bot onbekenderobot.`
3. `Mijn BTC-bot zegt dat hij onbekenderobot is.`

For every complete question the actual pure helper returned `True`, `_has_explicit_bot_name` returned `False`, and the actual owner-scoped page selector returned `{'bot_id': 129}`. The real FrontDoor then made its selected-bot read, and the real minimal controller delivered `clarification_required / workspace_bot_pair_unverified` with the following identical visible text:

```text
Ik kan deze afzonderlijke bronfeiten wel bevestigen:
Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
Paper bot 129: laatste opgeslagen besluit ‘hold’ zonder bevestigd handelspaar van 2026-12-18 14:12:22 CET.
De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
Het genoemde scorepaar bewijst niet welk handelspaar bot 129 gebruikt. Wil je eerst de vaste markt en de benchmarkkoppeling van bot 129 laten controleren?
```

Expected: preserve independently verified EUR facts if useful, but resolve the explicitly requested unknown name or ask which stored bot that name identifies. Do not select or direct the question toward page bot 129 solely because a preceding personal bot reference was accepted. An incomplete result status does not cure the wrong-target selection.

Reproduction used the existing public synthetic test `test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot` with `boundary='supported'`. In a `pytest.MonkeyPatch.context`, replace only its module constant `B18` with the complete question above, and wrap the test module's `_minimal_read_answer` to capture its real return value. No product functions, guard results, owner resolution results, or read outputs were overridden beyond the existing test's public owner/selector fixtures. All three invocations completed their existing supported-case assertions, including one selected read and no operation/action calls. These assertions currently enforce the page-bot result, so their success here demonstrates the missing negative case, not correctness of that result. FakeResponses is an in-memory client; no provider/network/DB call was made.

Repair boundary: page authority needs affirmative coverage of all relevant target references, including residual and corrected references, rather than recognizing a successful prefix/clause and ignoring the rest. Retain normal owner resolution for explicitly qualified requests and the existing partial/source/valuation/action guards. Do not fix by assuming an unknown name means the page bot.

## Checks and non-findings

- Independent six-module slice: **223 passed, 104 warnings, 16.77s, exit 0**. Modules: `test_cfo_live_partial_context_regressions`, `test_cfo_partial_context_boundaries`, `test_cfo_account_and_score_read_scope`, `test_finn_plan_design_context`, `test_finn_v2_source_moment_partial`, `test_finn_guided_read_recovery`. No skips or failed assertions in this slice.
- All retained named/quoted/bare/predicate/appositive/correction and NL/EN/DE variants in the delivered file pass. The previous exact `Ik bedoel mijn bot OnbekendeRobot` and `met naam` failures are closed; that does not transfer clearance to the variants above.
- Existing foreign-owner, explicit-other-asset, missing/partial selected read, one-read-per-turn and no-action assertions pass. This does not attest production auth or persistence.
- Independently repeated bot valuation statuses `unavailable`, `partial`, and `stale` with account availability deliberately left true: all preserve registered cost EUR10 separately, refuse certified EUR8 position value, omit its valuation moment, retain the directed historical-link question, and do not infer original purchase or order linkage.
- Fixture diff in `test_finn_guided_read_recovery.py` adds only nine `valuation_available=True` fields to already-available bot projections; original assertions remain unchanged. The real producer `portfolio_overview_service.py:113` emits per-bot `valuation_available` separately from `valuation_status`, so status alone was not a complete availability fixture. Negative incomplete-valuation rows remain incomplete. This reconciliation is justified and does not resolve the identity P2.
- Independently deep-compared matrix against deployed baseline `2157f7841401af9aa50a8ddd0498a46260ebf75c`: first 39 journeys and every non-journey policy/rubric field are equal. Current matrix has 45 journeys (the established 84-turn scope). No threshold or original-case change found.

## Evidence and bounds

Test command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with the six module paths above under `backend/fomoofficer-backend/backend/tests/`.

Focused log: `/tmp/cfo-six-source-qa-0aa9-focused.log`, SHA256 `4bf15c5acc56f0dc8b7d493ec27e0e5d4af3d74f63dbff669a1c323dd74cfa70`.

Delivered regression file SHA256: `38943c1ee2d57e376f7f536e0988537c11c152e4d63c1843076b4684356a841a`.

This is bounded local source/controller review, not a full backend gate, provider84 content assessment, real worker gate, production diagnosis, persisted-conversation/cursor proof, or live/auth/transport verdict. No ordinary or protected business data was read or written. Earlier source failures and the terminal live2157 failure remain unchanged; B34 remains UNVERIFIED. Fresh full gates and later immutable deployment-specific QA are still required.
