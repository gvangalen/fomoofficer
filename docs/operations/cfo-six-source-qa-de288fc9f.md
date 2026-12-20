# Independent source QA - de288fc9f

**NOT_ACCEPTED_SOURCE / NOT CLEARED. Two P2 blockers remain.** This is local read-only source/controller review, not provider, worker, CI, deployment or live acceptance.

Reviewed exact clean HEAD `de288fc9f3563e43358fd7a3212fe935e7c51b1e` in `/Users/gvangalen/.codex/worktrees/cfo-known-context-recovery/fomoofficer`, against application baseline2157. Reviewed the five changed services, new tests, matrix/harness delta and active six-context goal. No source or test edits by QA in this review.

## Findings

### P2 1: An Explicit Unknown Bot Name Is Replaced By The Page Bot

Locations: `backend/services/finn_v2_responses_front_door.py:2097`, `:2135`, `:8047`; `backend/services/finn_v2_run_service.py:2125`.

The expanded personal-bot page reference now reaches owner-verified supplemental bot reads, but the selector only rejects explicit different IDs, certain other-subject words, or names matching a DIFFERENT KNOWN saved object. An explicit UNKNOWN bot name is not positively resolved and does not invalidate page129. The new response wrapper then turns that page marker into the subject of the delivered partial answer.

Independent full FrontDoor -> minimal-controller probes, using the final public B18 fixture with its real owner-resolver/session-factory stub, actual catalog read calls and selector-scoped129 projection, both reproduce this:

> Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Ik bedoel mijn bot genaamd OnbekendeRobot.

And the quoted variant:

> Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen. Ik bedoel mijn bot ‘OnbekendeRobot’.

Both return `clarification_required / workspace_bot_pair_unverified` with:

> Ik kan deze afzonderlijke bronfeiten wel bevestigen:
> Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
> Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
> Paper bot 129: laatste opgeslagen besluit ‘hold’ zonder bevestigd handelspaar van 2026-12-18 14:12:22 CET.
> De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
> Het genoemde scorepaar bewijst niet welk handelspaar bot 129 gebruikt. Wil je eerst de vaste markt en de benchmarkkoppeling van bot 129 laten controleren?

The named user subject is never addressed or resolved; the clarification concerns129 instead. Merely keeping the final status incomplete does not make that subject substitution correct. Expected: preserve independent EUR score facts if useful, but resolve/clarify the explicitly named bot; a page hint must not establish that unknown name equals129. This is not a request to expand writes, invent a name match, or force a different owner. No production selector/cause is inferred.

Probe method without product changes: import `backend.tests.test_cfo_live_partial_context_regressions as t`; temporarily replace only `t.B18` with each quoted question under `pytest.MonkeyPatch.context`; wrap the test module's `_minimal_read_answer` reference in a recording spy that calls the real original unchanged; invoke `t.test_b18_selected_unbound_bot_and_explicit_pair_are_not_silently_a_different_bot(mp, 'supported')`. The fixture's original owner-scoped resolver checks still run. Inspect the spy's delivered result, not an invented marker or raw renderer alone. Both produced the text above. All provider responses/repository checkpoints remain local test doubles.

### P2 2: Rejected Bot Valuations Are Presented As Confirmed Current Facts

Locations: `backend/services/finn_v2_guided_read_scope.py:623`, `:630`, `:634`, `:639`; `backend/services/finn_v2_run_service.py:2194`, `:2208`.

The new named-bot value/cost branch verifies the account-level `valuation_available` flag and numeric equality, but does not check the selected bot's explicit `valuation_available` or `valuation_status`. Thus a rejected/stale bot value retained in the row survives the new fallback under the positive heading that these facts can be confirmed. Existing aggregate `verified_paper_asset_positions` correctly excludes such rows, but this new branch reintroduces their value.

Exact in-memory full-controller reproduction:

```python
from backend.tests.test_cfo_live_partial_context_regressions import (
    historical_rows, checked_answer, B26,
)
rows = historical_rows()
portfolio = next(r['data'] for r in rows if r['scope'] == 'read_portfolio')
portfolio['bots'][0]['valuation_available'] = False
portfolio['bots'][0]['valuation_status'] = 'unavailable'
answer = checked_answer(
    B26, 'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.', rows,
)
```

The account-level flag is deliberately unchanged True, so this tests contrary per-bot evidence rather than making the entire completed source unavailable. The same probe was repeated with status `partial` and `stale`; all three deliver `clarification_required / source_answer_unavailable` including:

> Ik kan deze afzonderlijke bronfeiten wel bevestigen:
> ...
> Voor Paper-bot 304: gelezen positiewaarde €8,00; geregistreerde kostprijs €10,00. Dit bewijst geen oorspronkelijke aankoop of orderkoppeling.
> Waarderingsmoment: 2026-12-18 14:20:00 CET.
> ...
> De gevraagde samenhang tussen deze bronnen is nog niet bewezen.

The question asks what the position is worth NOW. A caveat about order linkage does not qualify the separately unavailable valuation. The recovery must respect the bot's field-level availability, withholding that value or explicitly treating it as unverified/last-known when the source contract permits that. Independently supported cost/quantity may remain; no demand to discard all known facts. An account wrapper flag must not silently override an explicit rejected child valuation. This probe does not establish that an actual production adapter produced this conflicting source shape.

## Positive Checks And Limits

- Independent focused suite: **185 passed, 104 warnings, 16.50s, exit0**, no skips/failures. Modules: the16 live-partial regressions,13 partial-context boundaries, account/score-read scope, plan-design context, source-moment partial. Log `/tmp/cfo-six-source-qa-de288-focused.log`, SHA256 `1f846eca757a28f7c93dfb23bcb917097d38c89e203ad7412bdb4b4d5939e13c`.
- Original B05/B18/B26/B27/B31/B40 local regressions and refusal controls are green on this exact source. The targeted suite does not contain the unknown-name or rejected-bot-valuation probes above. Green185 is not clearance.
- Mutation/proposal guards remain present in the new wrapper; clause-level action checks refuse mixed second action requests in the existing boundary tests. Pure execution capability remains distinct from the repaired personal position/risk question. No action/proposal/provider call was made by these probes.
- B40's complete recency-question grammar consumes an anchored independent question and retains the original source times. The source disclaimer distinguishes last snapshots from new measurements/read/report times; unknown extra fields retain normal paths. Available/unavailable pair controls remain green.
- Partial answers remain `clarification_required`, retain the rejection and unresolved coverage gap, and put the complete visible clarification into `clarification.question` on the normal recovery branch. Existing worker/persistence paths were read, but actual stored exchange, cursor non-reuse, owner/conversation continuity and new runtime behavior were NOT executed/attested here.
- Additional current-source graph probes mutated a completed linked strategy or linked bot parent to999. On the exact B05 current-position question the controller correctly kept an incomplete independent-facts answer, did not force a selected parent, and did not declare the score condition satisfied. A dated B26 query still displays the literal portfolio-record association in its partial prefix; that is not promoted here to a resolved coherent current graph or a separately established blocker. Historical order/pair joins remain unproved. No B34 fabrication finding is invented.
- Whole matrix JSON was compared structurally: original39 journeys and all non-journey policy fields (`axes`, `hard_failures`, minimum, source/version) deep-equal2157. Six appended journeys yield45 journeys/84 questions. The seeder adds the selected held-instrument index and historical decision instant; it also changes the prior hardcoded `Andere AAPL` sibling label to the actual fixture symbol. Therefore original journey/rubric equality does not mean every generated source label is byte-identical. No provider matrix was executed by QA for this review.

## Corrected Test Provenance

Final `test_cfo_live_partial_context_regressions.py` checksum remains **`2bd442c447b8659d94f21d2d180fad094b90ed4513535d5322f0bea358acc875`**:16 cases, not the earlier13-case `ae5...` file.

The immutable baseline evidence for this exact strengthened file already exists: `/tmp/cfo-six-local-reds-frozen-2157-delivered.log`, **7 failed / 9 passed / 1 warning / 1.47s / exit1**, SHA256 **`cc604bc1c26c78e8222501ba8da0e3d67b77939c6804af55dba66ca3867045c9`**. The log prints the pre-imported unchanged application's runtime path; that checkout's backend tree was independently diff-verified equal to2157. This includes all three final negative B18 cases, not only the earlier13-case baseline. The test-author report was updated to that final evidence; its final checksum was `a7ecb2c4499585e2cd9575807809288653eb14c86e22ed7c4bb881e5043b2f66`. Earlier intermediate13-case and harness-error logs are retained, not used as final baseline proof.

The same file passed16/16 on moving Build code before this freeze; that development measurement was never called independent source acceptance. No original assertion was lowered to make those passes.

## Scope And Handoff

Source remained exact de288 and clean during review. Only this `/tmp` report was written; no tests, product files, fixtures, main/deploy state or agent tasks were modified. Local tests and in-memory probes only; no real provider, DB, protected runner, production or broker connection. No official live QA is active.

Close both P2 boundaries with retained negative/positive controls, then request review of a new exact freeze and run the complete required backend/provider84/worker gates. The scoped original repairs, source tests and mobile integration do not override these findings or constitute release acceptance.
