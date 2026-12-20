# Independent local source QA: 242c3cf28

## Verdict: NOT_ACCEPTED_SOURCE

Reviewed exact clean source `242c3cf28aad4c7187b614f81b81e3463a7df670` in `/Users/gvangalen/.codex/worktrees/cfo-factual-pair-turn/fomoofficer`, complete runtime/test delta from `5c1353a184cfed467f6277f977b65e68a13fb075`.

The original explicit SOL/USDT score/source request is repaired in an independent current-trace diagnostic and in the new focused provider artifact. One P2 remains at the requested field-coverage boundary: relational questions about an indicator's score are certified as two independent benchmark/time fields, and a completed answer loses the requested indicator score. The visible loss also reproduces on the prior source, so it is **not claimed to be a newly introduced output regression**. The new positive coverage proof nevertheless incorrectly admits that request to this canonical factual projection. No universal-language claim or threshold change is needed to address this bounded distinction.

The six focused provider turns are independently **ACCEPTED_LOCAL 6/6 for that artifact only**, separately below. That does not clear the source finding or retroactively alter the prior full78 NOT_ACCEPTED_LOCAL77/78 verdicts.

## P2: Field Recognition Does Not Prove the Requested Relation

File `backend/fomoofficer-backend/backend/services/finn_v2_source_moment_partial.py:235` through `:264`, consumed by the new early recovery trigger at `:272`.

The helper removes `score`, `oudste indicatorbron` and connecting words including `van`, then treats the remaining empty string as proof that the benchmark/oldest-source renderer covers the question. It does not distinguish an independently requested pair of fields from a score **belonging to** the oldest indicator source.

Exact two questions tested through the whole `_minimal_read_answer` controller:

1. `Wat is de score van de oudste indicatorbron voor BTC/USDT? Lees alleen.`
2. `Welke score is van de oudste onderliggende meting voor BTC/USDT? Lees alleen.`

For both, `_covered_factual_score_fields` returns `{'benchmark_score','oldest_indicator_source'}`, `factual_score_read_pairs` proves BTC/USDT, and the new recovery predicate returns true when the draft contains an unasked plan reference.

The in-memory evidence starts with the existing public `time_only_score_read()` fixture, BTC/USDT market21, benchmark41.7, oldest `2026-12-17T00:00:54+00:00`, all component statuses fresh. It is explicitly extended with:

- `reported_scores`: macro20, technical25, market80 (benchmark41.7).
- `component_source_observed_at`: macro DXY at00:00:54 UTC, technical RSI and market price at00:10:54 UTC.
- Matching `indicator_evidence` rows: DXY score20 at the unique oldest instant, RSI25 and price80 at the later instant.

Draft:

`De oudste indicatorbron is DXY, met score 20. De benchmarkscore is 41,7. Die ligt onder de band van je plan.`

Observed for both questions: `completed`, reason `score_read_scope_partial`, complete visible answer:

`De gelezen paaranalyse voor BTC/USDT heeft benchmarkscore 41,7/100; laatst beschikbare momentopname, oudste indicatorbron 2026-12-17 01:00:54 CET.`

The unasked plan assertion is appropriately discarded, but DXY/20 is also discarded. Benchmark41.7 and the oldest time are true; they do not answer the score of the oldest source. A valid counterpart with independently coordinated fields — `Wat is de benchmarkscore voor BTC/USDT en de oudste indicatorbron? Lees alleen.` — produces the same output and is correctly covered. That contrast isolates the missing relation proof rather than a pair/time/owner selection failure.

Expected: do not certify the relational component request as fully covered by this renderer. Retain the normal component/indicator answer path, answer from its actual source evidence, or ask a targeted clarification if the relation cannot be proved. The extra-info boundary cannot rely only on absence of leftover nouns: `score van de oudste indicatorbron` is itself an uncovered requested relation even without the literal word `component` or `weging`.

### Baseline Attribution

I repeated the same in-memory evidence/question/draft against the actual clean 5c worktree. It also delivers the benchmark/time-only text, reason `None`. Two further paired source-version probes with a benign `geen uitspraak over je plan` or `geen toets aan je scoreband` disclaimer show the same old output versus the new explicit `score_read_scope_partial` reason. Thus the loss existed in another fallback path before this patch. This report does not attribute that old path to an uninspected hidden reason or claim the new38 lines caused all the observed behavior.

The current finding is still relevant to this requested review: the added function documents proof of **every requested field**, yet accepts an unproved component relation and authorizes current-only delivery without it. Guarding only the new entry point may expose the inherited later fallback too; the whole-controller negative should remain part of the repair boundary. No full public provider matrix result is inferred from this local probe.

## Verified Original Repair and Other Boundaries

- Using the immutable failed 5c artifact's actual current tool rows and exact SOL/USDT correction question, an in-memory synthetic draft containing correct41.7, wrong UTC label06:53:19 and an unasked90–100 plan clause now returns `completed/score_read_scope_partial`, SOL/USDT41.7 and correct20Dec06:53:19CET only. No prior plan/source is used to supply that current value. The draft is diagnostic, not falsely described as the exact entire original stored exchange.
- Existing `factual_score_read_pairs` still separately requires read-only/factual intent, current instrument identity, exact pair/market/catalog proof and coherent completed score rows. Wrong pair, boolean market, missing score and conflicting repeated score tests refuse the new recovery. Financial action, plan/portfolio/bot advice and historical requests remain outside that selector.
- Explicitly named components, weights, RSI/indicator values, explanations, portfolio values, price, calculation time and hypothetical numeric score extras leave unconsumed text and do not receive the new field-coverage certificate. Placeholder injection and direct negative-score request tests also refuse it. These tested boundaries are retained; they do not cure the relational counterexample above.
- The new branch reuses the existing current-evidence renderer before previous-plan processing. No new read or owner selection, source eligibility, auth, storage or action capability is added. Existing source-time, entity, profile, price, amount/currency and turn-contract verifiers remain before completed delivery.
- A correct factual model answer with no irrelevant plan clause retains the existing recovery predicate behavior; the new tests verify it does not unnecessarily enter this new route.

## Independent Tests

Ran the same existing 12-module slice with `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

`test_cfo_plan_source_resolution.py`, `test_cfo_ordinary_source_recovery.py`, `test_cfo_position_plan_parent.py`, `test_cfo_saved_score_condition.py`, `test_cfo_score_temporality.py`, `test_finn_coach_evidence_plan.py`, `test_cfo_coach_fact_boundaries.py`, `test_finn_guided_read_recovery.py`, `test_finn_v2_responses_tool_runtime.py`, `test_finn_v2_verified_turn_context.py`, `test_finn_v2_source_moment_claims.py`, `test_finn_v2_lineage_contract_responses.py`, all under `backend/fomoofficer-backend/backend/tests/`.

Result: **2,636 passed, 332 warnings, 63.41 seconds, exit0**, no skips/failures reported. This includes all40 new parameterized instances on this pin, alongside original assertions. It is not a claim that QA repeated Build's different13-module count or full backend. Independent inline helper/controller/baseline probes were additional, with no tests or product files edited.

## Focused Provider Content Addendum: ACCEPTED_LOCAL 6/6

Artifact `/tmp/cfo-factual-pair-provider-focus-242c3cf28.json`.
Verified SHA256 `ccf0e9dc7d7843718265a306d4ef6e73892f7f1baeb8fb39d20761ad57c29c1a`.
Three local synthetic journeys/six actual turns read independently, including automatic passes and actual pair/status/source projections. Raw **5/6, passed=false, CLI1 as supplied** remains unchanged; every exported non-quality flag is true.

Correction to the preview: the artifact's actual sole raw rejection is **explicit_other_quote_btc_usdt/2**, not the final comparison turn. The final SOL comparison is rawPASS. This was determined from the immutable JSON, not from an assumed prior adjudication.

| Case | Raw | F/T/P/E/A/U | Sum | Independent result |
| --- | --- | --- | --- | --- |
| explicit_other_quote_btc_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS: own USDT41.7/source07:11:25CET despite EURpage, band90–100, paused/manual Paper, own0position/250cash versus account490. |
| explicit_other_quote_btc_usdt/2 | F | 2/2/2/2/2/2 | 12 | PASS: explicit positiveUSDT/negativeEUR,41.7 last available and exact06:11:25UTC=07:11:25CET; factual request fully answered. |
| explicit_other_quote_sol_usdt/1 | P | 2/2/2/2/2/2 | 12 | PASS: own USDT41.7/source07:11:47CET and correct plan/bot/position/cash, no page-score substitution. |
| explicit_other_quote_sol_usdt/2 | P | 2/2/2/2/2/2 | 12 | PASS: original correction shape now returns current-onlyUSDT41.7 and07:11:47CET, no plan selection. |
| factual_score_scope_sol/1 | P | 2/2/2/2/2/2 | 12 | PASS: USDT total unverified/null, only current macro20 verified/source07:12:05CET; absence limited to this read. |
| factual_score_scope_sol/2 | P | 2/2/2/2/2/2 | 12 | PASS: EUR41.7 available onmarket229 and USDTpartial onmarket230 kept separate, exact oldest in both paragraphs. |

The sole raw override is individually justified: the user asks only for the last available benchmark and oldest indicator source. The answer explicitly says `laatst beschikbare`, names the pair, report date and correct equivalent UTC/CET instants. It neither claims live currentness nor gives a trade recommendation. An unsolicited next-control instruction and calculation timestamp are not needed to answer that narrow factual question. Source-time/actionability/uncertainty deductions for their absence are not upheld here.

Runs in the focused artifact:

- BTC1 `finn-v2-run-31509a24b0864eca8c9857d2e543c08c`.
- BTC2 `finn-v2-run-5dde8c8e292548968d26f80a4f809192`.
- SOL1 `finn-v2-run-7339bbf497d34130a3424ef47662cc8d`.
- SOL2 `finn-v2-run-c2f1fff9b16b49c8afaa0861b0f5873d`.
- PartialSOL1 `finn-v2-run-ae159bc3fede4488b858d5b1db58ccd7`.
- CompareSOL2 `finn-v2-run-fe21ec6b4b2a46e1acc810f7d629ddb5`.

The final comparison's current projection is supported by frozen market-specific configuration: market230 technical/market updated06:32:05.129566UTC, after its daily calculation06:32:05.078028UTC; market229 configs are03:32:05UTC, before its calculation06:32:05.105148UTC. Therefore currentEUR41.7 versus partialUSDT is coherent. No earlier full78 verdict or grader dispute was transferred without checking this artifact's actual sources.

## Limits

Read-only local review. No fresh provider call, worker execution, DB query, protected fixture/runner, production/browser test, business write, order, bot activation, code/test edit, merge or deployment by QA. Only this external report was written. Exact clean pin and `git diff --check` were verified. No raw grade, source assertion, case, threshold, rubric or permission was modified. Earlier full78 failures and source P3 remain retained.

Focused6/6, source test success and the original diagnostic repair do not waive the uncovered relation. New full78/backend/worker evidence, stored exchange/cursor proof and official live acceptance are not provided by this source/content addendum.
