# Six live handoff regressions: local test-authoring handoff

Status: TEST_AUTHORING_COMPLETE; BASELINE_RED. No source/release/live acceptance.

## Deliverable

One new test file only:
`/Users/gvangalen/.codex/worktrees/cfo-known-context-recovery/fomoofficer/backend/fomoofficer-backend/backend/tests/test_cfo_live_partial_context_regressions.py`

SHA256: `2bd442c447b8659d94f21d2d180fad094b90ed4513535d5322f0bea358acc875`.

Sixteen cases cover the six sanitized B05/B18/B26/B27/B31/B40 questions and narrow controls. No existing test/assertion/rubric was modified. No QA product edit or commit. Build's concurrent product modifications are preserved, not attributed to QA. B34 remains UNVERIFIED and is not included as a supposed execution defect.

## Pinned Baseline

The requested Build worktree began at clean `2157f7841401af9aa50a8ddd0498a46260ebf75c` but received concurrent Build service edits while tests were being authored. Therefore its exploratory test results are NOT the final baseline.

The final test run explicitly pre-imported `backend.services.finn_v2_run_service` from the unchanged application checkout:
`/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`.
That checkout HEAD is `faa7073a21218fb5d6d7a202b1dae6649b14fbb5`; independently verified `git diff --exit-code 2157f7841401af9aa50a8ddd0498a46260ebf75c -- backend/fomoofficer-backend` returned 0, and backend status was clean. It is application/test-fixture equivalent to the target release, not represented as a checkout whose HEAD literally equals 2157.

The log prints the imported runtime file path. Pytest used that checkout's `pytest.ini`, explicit `PYTHONPATH=backend/fomoofficer-backend`, `--import-mode=importlib`, and the absolute new test-file path from the Build worktree. This prevents the moving Build services from becoming the baseline merely because the new test file resides there.

Final log: `/tmp/cfo-six-local-reds-frozen-2157-delivered.log`.
Result: **7 failed, 9 passed, 1 pytest warning in 1.47s; exit 1**. Import-time Pydantic warnings are also visible. No skipped/xfail cases. All seven failures are content/intent assertions, not a harness exception.

Separate development-only run of the identical final test file in the moving Build worktree: **16 passed, 103 warnings in 2.58s; exit 0**, `/tmp/cfo-six-local-development-selector-bound.log`. This is not a pinned source review, provider test, full regression gate or acceptance of the implementation. It does not replace the retained 2157 baseline.

## Case Ledger

| Handoff | Synthetic boundary | Final baseline |
| --- | --- | --- |
| B05 | Exact current BTC/EUR position/plan/score/Paper question, completed score and complete valued owner portfolio, two saved plans but no completed active setup/strategy or invented target. Bare plan question must preserve independent known score/position plus directed clarification. | RED: generic unavailable, coach_source_incomplete/paper_bot_cash_missing; known facts lost. This is a local answer-boundary failure, not proof that live used these reads/reason. |
| B18 | Real FrontDoor -> minimal controller with exact question and `/bot`/129 workspace hint. Owner resolver stub proves owner7 bot129/strategy21/setup19; separate held304 EUR sources remain distinct. Selector-bound129 reads return only legacy129 status/history; ordinary history contains304, never an unsolicited129 decision. | RED on supported positive: wrong anonymous buy/paused draft is rejected, but final output is only `Ik heb je vraag nog niet volledig beantwoord.` / turn_contract_mismatch, without identified129/hold/unbound plus separate EURscore. Does NOT reproduce delivery of the wrong live bot text; it covers missing useful resolution on this bounded producer seam. Three refusal controls PASS. |
| B26 | Exact dated304 proposal/originalpair/currentvalue/cost inquiry. Separate executed fill has decision_id=None/pair=None; current owner valuation8 and registered cost10 remain available. | RED: generic cannot-substantiate text is accepted unchanged with status completed; requested current fields absent. No historical pair or fill-to-proposal relationship is demanded/invented. |
| B27 content | Exact natural falling-BTC personal-plan/bot/risk question, capability-only draft, independent known owner facts with no forced parent. | RED: generic unavailable loses score/position/context. |
| B27 intent | Exact mixed personal question versus a supported pure automatic-execution capability question. | Mixed exact question RED: capability predicate True. Pure capability control PASS. This is measured local classifier behavior only. |
| B31 | Exact multiple-Bitcoin-plan/red-position question, wrong cost-acquisition redirect as draft, two-plan inventory and independent valued position/score. | RED: generic unavailable rather than relevant facts/directed plan relationship question. Does not reproduce the identical delivered live cost redirect. |
| B40 | Exact two-pair score/oldest question INCLUDING `Zijn dit nieuwe actuele metingen?`, separately attested synthetic EUR41.7 and USDT51.7 with distinct old source instants. | RED: generic clock-denial draft accepted unchanged as completed. Same comparison WITHOUT the freshness question PASS. No forced live score or hidden selector assertion. |

Remaining controls PASS: unavailable second pair cannot fabricate51.7; old snapshots cannot be promoted to newly measured sources; correct single-pair score/clock survives; unavailable current score cannot be filled with41.7. Together with pure capability, ordinary comparison and the three B18 refusal controls these are the nine passing cases.

## Fixture And Scope Checks

- Reused existing public `current_rows`/`score_evidence` synthetic helpers, never production/protected/holdout exports.
- Known Paper valuation explicitly supplies bot valuation_status=available, valuation_available=True, valuation_as_of, quantities/value/cost/cash and account totals. A fixture precondition checks the existing verified_paper_asset_positions helper really recognizes the BTC aggregate0.1/value8. Early incomplete inherited valuation metadata was corrected, not an assertion weakened.
- Partial rows intentionally omit active setup/strategy/bot reads; contract targets remain empty. A complete inventory containing two real synthetic names is not a forced unique selected parent. Assertions require independent facts, not a guessed fit/hold recommendation.
- Historical proof uses the existing decision/fill projection shape. A separate fill is not automatically joined to the current position or historical proposal, and current valuation pair is not original order-pair proof.
- B18 includes a functioning owner-bound resolver/session-factory stub, not merely a trusted-looking UI hint. The original owner resolver method is exercised as a fixture precondition. Owner reads assert owner7. Fresh reads bound to129 produce only the legacy129 unbound linked bot/active automatic status/hold reason; they cannot return304. Positive output must retain129, hold/no-order, unknown fixed pair and independent EUR41.7; no129-as-EUR-bot or direct129-paused assertion. Missing selected reads return unavailable; foreign owner has neither129 in owned inventory/portfolio nor a successful owner lookup; explicit ETH request cannot gain BTC129 authority. Those negatives may clarify but cannot invent the unread129 reason. These are local input/output boundaries, not claims about unknown production selectors. The fake checkpoint repository/session deliberately performs no storage; this is NOT persistence, auth, DB, cursor or actual live owner-resolution attestation.
- FrontDoor FakeResponses uses actual catalog names: get_personal_coaching_context, get_decision_history, get_current_asset_scores. The fake returns only scopes declared by each call. Every observed call must be read-only (operation_id=None), and completed history must actually reach the trace before the B18 content assertion.
- New tests are expected to fail until Build repairs the behavior. They are not skipped or relabelled accepted. No original matrix/rubric/threshold changes.

## Retained Exploratory Limitations

Exploratory logs remain untouched. The first moving-worktree run used an unsupported pure-capability wording and a misspelled tool name, and a later owner-factory attempt lacked a checkpoint stub. Those failures are NOT product findings. Corrected final tests use the existing supported pure-capability form, actual tool catalog, explicit valuation metadata and a storage no-op. The first frozen command also had a parenthesis typo before tests executed; its log is retained, not counted.

Other retained diagnostic logs include `/tmp/cfo-six-local-reds-baseline.log`, `/tmp/cfo-six-local-reds-frozen-2157.log`, `-2.log`, `-final.log`, `-complete.log`, `-complete2.log` and `-selector-bound.log`. Only `-delivered.log` with the final file checksum above is the final pinned baseline. Earlier13-case7/6 and later16-case7/9 logs are kept distinct. Development outputs on concurrent Build edits are not product acceptance or an immutable source gate.

QA did not invoke a real provider, database, protected workflow, production endpoint, deploy, order, bot activation or new agent in this assignment. No official live QA was restarted. Independent source/content acceptance and final frozen full gates remain separate later work.
