# Independent LOCAL source QA: readiness and position parent

Terminal source verdict: **NOT_ACCEPTED_SOURCE** on `7e7d9d75e5517ace1c41e7ec535d2680381f0a49`. One related P2 selector family remains, independently reproduced in the helper and actual FrontDoor read-call sequence. No live/protected/provider acceptance.

Reviewed owned primary worktree `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`, exact clean freeze7e7d, CFO product/test delta since source-reviewed `bba414924bf94550ada3622b99c5af15aac78619`. Initial dirty snapshot at70f was exploratory only and is not the final review authority. The intervening mobile/report/ops integration is unrelated to this scoped CFO review and is not independently signed off here. Read canonical QA/process/status, active CFO goal and prior source handoffs. No product/test edits, DB/business fixture writes, provider/API calls or production/protected access.

## P2: Current position parent overrides an excluded or unresolved plan reference

`backend/fomoofficer-backend/backend/services/finn_v2_bot_position_coach_answer.py:125-157` establishes current-plan scope by required personal/position words and a finite exclusion list. It does not affirm the complete requested plan referent. The exact-instrument inventory proof is strong for the held position's *actual parent*, but it is not proof that the user asked to assess that parent.

Independently reproduced exact inputs:

1. `Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik niet het gekoppelde plan. Lees alleen.`
2. `Wat betekent mijn BTC/EUR-positie voor mijn plan? Niet het huidige plan, lees alleen.`
3. `Wat betekent mijn BTC/EUR-positie voor plan Groei? Lees alleen.`

For all three, `current_position_plan_request` returnsTrue and `position_plan_inventory_target` returns the held parent77/strategy12/bot31 from the existing public `parent_reads()` fixture. `Groei` is not that parent's name and is absent from the source inventory. The first two explicitly exclude the selected current parent.

Full `FinnResponsesFrontDoor.run` with the same existing read stub independently confirms the first and third start TWO reads:

```text
1 {'asset': 'BTC', 'quote_currency': 'EUR', 'environment': 'paper'}
2 {'asset': 'BTC', 'quote_currency': 'EUR', 'environment': 'paper',
   'setup_id': 77, 'strategy_id': 12, 'bot_id': 31}
answer_kind = selected_portfolio_plan_read
proposal_analysis = None
```

The second read is deliberately returned unavailable by the public-style stub. Visible result is `Ik kan deze setup en je Paper-portefeuille nu niet samen controleren.` That is NOT claimed as a delivered wrong investment recommendation. The demonstrated defect is already the canonical read/subject takeover: the wrong or explicitly excluded parent is selected instead of leaving resolution/clarification in control. No owner leak, order or action is demonstrated.

The comparison control `...voor mijn andere plan?` is correctly refused by both helper/gate. That does not cover unrecognized names or explicit negation of the current referent. Other Security/Architecture temporal/named-tail findings were reported by Build; those are not relabeled as my independently executed probes.

Expected: affirm the entire request as current personal position -> generic current own plan with only bounded source-read instructions. Unresolved added names/clauses and exclusion of that parent must not be consumed as proof of the current parent. Do not solve this solely by adding another adjective or name to the negative list. Ordinary resolver/clarification may handle unsupported formulations without broadening read authority.

## Reproducible Local Probe

Existing public fixture and actual FrontDoor; no provider client or network/API dependency:

```python
import asyncio
from backend.tests.test_cfo_position_plan_parent import parent_reads
from backend.services.finn_v2_responses_front_door import FinnResponsesFrontDoor

q = 'Wat betekent mijn BTC/EUR-positie voor mijn plan? Gebruik niet het gekoppelde plan. Lees alleen.'
calls = []
async def reads(call):
    calls.append(call)
    if 'read_saved_setup_inventory' in call.read_tools and 'setup_id' not in call.inputs:
        return parent_reads()
    return {'status': 'unavailable', 'results': []}

front = FinnResponsesFrontDoor(client=object(), session=object(), user_id=7,
    run_id='qa-source-only', model_led_coach=True)
front.reads = reads
result = asyncio.run(front.run(message=q, instructions='Read only.', locale='nl',
    conversation_context={}, verified_asset=None))
print([c.inputs for c in calls], result.response.answer_kind, result.proposal_analysis)
```

Observed selected call and kind as above. Repeat with `...voor plan Groei? Lees alleen.` gives the same selected parent. No source/test files are patched. An initial probe had a reporting-only `call.tool` AttributeError after captured calls; it was rerun correctly using `call.inputs`, producing the complete result quoted here. No actual provider call occurred; an unsupported control route with `client=object()` merely raised the expected local AttributeError from that dummy object and supplies no content proof.

## Other Scoped Source Review

- Reviewed shared score-sufficiency read intent, topic recognition and read-only classifier gates. Change reuses the established current owner-bound read bundle; no new execution path observed. Existing selected-bot/proposal/draft routes remain separate.
- Reviewed score-condition readiness, exact-band immediate premise tracking, one-sided necessity/sufficiency, prohibited entry grammar, no-filter refusal and date/clock masking. Source-clock verification remains separate. These checks are bounded language recognition, not universal semantic proof.
- Reviewed per-number source-context inspection classification and date masking. No independent new measured-score waiver established in this review; the old70f content artifact has a separately proven wrong UTC body claim, documented in the all78 report, not waived by this source assessment.
- Reviewed position proof: complete exact asset/quote inventory, unique positive Paper holding, strict positive integer IDs, one matching setup/strategy/bot and instrument catalog/market checks. Multiple/duplicate/incomplete/Live/foreign/historical/named/ID cases have passing existing tests. Those facts prove the current parent but do not fix the requested-subject problem above.
- The new helper and FrontDoor both call `current_position_plan_request` on7e7d, closing the earlier dirty helper/FrontDoor discrepancy. The remaining P2 is the adequacy of that shared question proof itself.
- No other scoped product blocker established beyond this selector family. Build's newly proposed affirmative grammar is not part of this reviewed freeze and is not pre-approved.

## Validation Actually Run

Verified venv `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

- `test_cfo_position_plan_parent.py`
- `test_cfo_saved_score_condition.py`
- `test_finn_coach_evidence_plan.py`
- `test_cfo_coach_fact_boundaries.py`
- `test_finn_v2_source_moment_claims.py`
- `test_finn_v2_source_moment_partial.py`

Independent result: **648 passed**, 104 warnings, 14.13s. Additional helper and FrontDoor probes above. Build's1210-test result and interrupted/full backend runs are separate evidence, not independently rerun. No tests added or assertions changed.

## Separate Content Verdict And Limits

All78 immutable70f provider turns were independently reviewed in `/tmp/cfo-score-band-70f5-provider-all78-qa.md`: **NOT_ACCEPTED_LOCAL72/78**, artifact hash `194c15ea2624019bebc803ff01dbf3ded38044ba1c0b35014eda3dde0b02942a`. That report retains the four unnecessary clarifications, wrong current-parent read, and a separately discovered automatic-pass MSFT UTC/CET contradiction. No later local fix accepts old failed turns.

This source review did not rerun provider78, full backend, worker action matrix, auth, publicHTTP/SSE, live browser or persisted cursor/clarification tests. It does not sign off unrelated integrated mobile changes or a production SHA. No protected/sealed data inspected. Old bba limited source clearance and subsequent failed source/content/live verdicts remain preserved. A new exact freeze and fresh applicable gates are required after the selector repair.
