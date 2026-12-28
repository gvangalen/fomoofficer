# Independent Source QA: 47971f77d

## Verdict
**NOT_ACCEPTED_SOURCE. One independently reproduced P2 family: an additional direct bot edge under the selected held parent, absent from the complete inventory, is silently excluded and does not invalidate full account-plan completion.** The actual coherent EUR/USDT account regression is repaired in the pure local positive, and667 tests pass, but those results do not waive this source-coherence gap.

Exact clean pin: `47971f77da198ba8f213548b8f46139c391dd47c`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-known-context-account-release/fomoofficer`.
Base: `9b7c2f81f2fec86ee4a10a8f533456259fead130`.
Inspected complete delta:13-line dependent read-state change, one new public synthetic test file and its source fixture. No original assertions, rubric or public matrix changes. Worktree clean before and after independent QA.

The9b terminal content report remains **NOT_ACCEPTED_LOCAL83/84**, raw79/84CLI1. This source review does not change it or claim provider/runtime/live acceptance for479.

## P2: Direct Child Membership Is Lost Before Completion
Primary location: `backend/fomoofficer-backend/backend/services/finn_v2_coach_source_fallback.py:1696`, new `linked` selection in `_account_inventory_read_state`.
Related existing final gate: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1515`, `current_owner_source_conflicts`; its direct actor comparisons consider known inventory actor IDs but do not flag this additional same-parent direct bot absent from the supplied child collection.

The correction correctly avoids demanding that a genuine USDT sibling read match the held EUR parent. However, selecting direct bot observations only where `bot_id==held_bot_id` also discards a completed, fully typed **same-parent** direct edge that contradicts the complete inventory. That edge is not a coherent independent sibling: its `setup_id` is the held parent20434, whose supplied `linked_bots` contains only9644. The whole Paper portfolio contains9644 and9645, not999. The final source graph reports no conflict, and the account renderer still publishes a fully joined current EUR-plan/score/hold explanation.

Three measured variants of the same family:

|Additional completed direct bot|Complete inventory contradiction|Actual final result|
|---|---|---|
|bot999/setup20434/strategy14851|Unknown extra actor absent from complete parent child list and whole Paper snapshot|completed/account_inventory_plan_projected; full EUR90-100/hold|
|bot999/setup20434/strategy14852|Actor absent; strategy14852 belongs to the separate USDT parent20435, not20434|same completed result; graph conflicts empty|
|bot999/setup20434/strategy999|Actor and strategy absent from complete held-parent graph|same completed result; graph conflicts empty|

All three preserve the original selected9644 observations. Thus this is not just a missing-current-read case or a replacement of the user's chosen actor. It is an extra incompatible completed observation in the same relevant parent graph. Different IDs do not by themselves prove that the relationship is independent/coherent. Checking every observation only of the already chosen IDs is insufficient for this complete-membership contradiction.

### Minimal Public Reproduction
Run from the exact worktree using the existing validation venv and public new fixture. This is a pure in-process controller probe; it does not dispatch any provider/read tool or access a database.

```python
from copy import deepcopy
from backend.tests.test_cfo_account_sibling_reads import public_case, account_answer
from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts

case, contract, _ = public_case()
rows = [r for call in case['tool_trace'] for r in call['result']['results']]
extra = deepcopy(next(r for r in rows
    if r['scope'] == 'read_linked_bot' and r['data'].get('bot_id') == 9644))
extra['data'].update(bot_id=999, setup_id=20434, strategy_id=14852)
case['tool_trace'].append({'result': {'results': [extra]}})
conflicts = current_owner_source_conflicts(tuple(rows + [extra]), question=case['question'])
answer = account_answer(case, contract)
print(conflicts, answer.status, answer.reason)
print('ETH/EUR' in answer.text and '90–100' in answer.text and 'hold' in answer.text)
```

Actual: empty conflict set, `completed`, `account_inventory_plan_projected`, True.
Question is the exact public9b account question: `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.`
Prepared draft is the original generic bad account answer, not an injected correct joined answer. The current controller rebuilds the final complete plan body despite the extra incompatible edge.

Expected: identify this relevant completed direct child/parent/strategy-membership conflict and do not authorize a joined current parent/bot/score/hold answer from a graph declared complete but contradicted by that direct observation. Independently safe account facts may remain with a bounded targeted explanation. Preserve the genuine coherent sibling positive; do not reinstate the old blanket requirement that every direct source describe one parent.

### Baseline Comparison And Severity Bound
For the first variant (999/20434/14851), a pure in-process comparison loaded the immutable9b version of this service from Git objects, without modifying files. Under479 `_account_inventory_read_state` returns `(True,True,True)` and the final controller delivers full EUR-plan/hold context. Under9b the same probe returns `(False,True,True)` and the controller does not deliver that joined context. This demonstrates newly enabled completion; it is not a claim that9b's original generic account response was good.

The delivered479 body in this probe still names actual9644 rather than999 and keeps the correct50/band90-100. No wrong-owner execution, fabricated order or wrong numeric score is claimed to have been demonstrated. The P2 is the missing complete-current-source-coherence boundary, including the concrete incompatible parent/strategy relation variant, not a fictional observed order or a universal language failure.

Additional probes with an unknown other parent or unrelated stock direct read also completed; they are not separately raised as blockers here. This finding is deliberately confined to the same relevant held-parent membership contradiction, not a demand to let arbitrary unrelated sources block every question.

## Positive Repair And Fixture Fidelity
The unmodified public case now completes with reason `account_inventory_plan_projected`, retains498/490/8/10, actual held bot9644/ETH-EUR parent20434/strategy14851, full90-100/current50, own hold/reason/pausedmanual and correct source clocks. It does not use the zero-position USDT sibling's score/parent for the held position.

Independent comparison with immutable `/tmp/cfo-six-provider-full84-9b7c2f81f.json`, journey`account_multibot_paper_on_live_page`, turn1:
- Exact question equals the artifact question.
- `previous_bad_answer` equals the entire artifact answer.
- All flattened `tool_trace[].result.results[]` source rows are deeply equal, in the same order.
- Six call envelopes are intentionally reduced, so the complete tool traces are NOT byte/deep-equal: fixture keeps name/arguments/result.results, while call IDs/timings/status and outer evidence/price-boundary metadata are not retained. This is a faithful source-row/controller fixture, not a full provider/transport/persistence replay.
- The existing public turn-contract fixture has empty targets and no coach evidence plan, appropriate to this whole generic account renderer test. It is not owner authentication or a new selection authority.

## Validation Actually Run
Existing venv; no repository/test edits:

```text
env PYTHONPATH=backend/fomoofficer-backend PYTHONDONTWRITEBYTECODE=1 \
  /tmp/cfo-integrated-validation-venv/bin/python -m pytest -q \
  --disable-warnings -p no:cacheprovider <ten modules below>
```

**667 passed,105 warnings,0 skips/failures,59.11s**, exit0:
- `test_cfo_account_sibling_reads.py`
- `test_cfo_account_held_plan_context.py`
- `test_cfo_owner_inventory_coverage.py`
- `test_cfo_plan_source_resolution.py`
- `test_cfo_exact_pair_zero_position.py`
- `test_cfo_ordinary_source_recovery.py`
- `test_cfo_live_partial_context_regressions.py`
- `test_cfo_runtime_parent_regressions.py`
- `test_finn_coach_evidence_plan.py`
- `test_finn_personal_coaching_context.py`

These are ten modules, not a full backend/provider gate. Existing Pydantic/config warnings are not suppressed skips. Author708/earlier QA670 numbers overlap and are not added as extra coverage.

## Independent Controller Boundary Batch
Using the public actual-row fixture, additional observations were appended without weakening the inventory or original draft.

|Probe|Actual observation|
|---|---|
|Unmodified coherent global account plus EUR/USDT reads|completed/account_inventory_plan_projected; correct account totals and own EUR plan/hold|
|Repeated selected setup ID, changed maximum score bound|clarification_required/current_owner_sources_conflict|
|Repeated selected strategy ID, changed parent|same conflict refusal|
|Repeated selected strategy ID, changed pair/market|same conflict refusal|
|Repeated selected strategy ID, changed base amount|same conflict refusal|
|Repeated selected bot ID, changed parent|same conflict refusal|
|Repeated selected bot ID, Live true|same conflict refusal|
|Repeated selected status ID, changed mode/active/state|same conflict refusal|
|Unknown strategy ID under held parent|same conflict refusal|
|Unknown bot ID under held parent|completed full plan/hold; P2 family above|
|Repeated portfolio snapshot with changed position value|clarification_required/account_inventory_sources_unverified; no joined plan/hold|
|Additional unknown plan correction in whole question|completed original generic bounded account draft, no joined plan/hold; the narrow known-parent takeover was not granted|
|Selected bot ID, changed name|clarification_required/current_owner_sources_conflict|
|Selected bot ID represented as float9644.0|same conflict refusal|
|Selected bot ID, different market|same conflict refusal|

The new eight-negative tests and same-ID status-conflict test pass; they do not cover the additional direct child absent from the complete inventory. Raw same-ID protections generally remain effective in the measured batch. This single additional membership family is consolidated rather than reported as separate per-field faults.

## Limits
Read-only local source review. No provider/DB/shared business/protected/production/browser call, fixture creation in a database, deployment, source/test/assertion/rubric/artifact edit or new agent was performed by QA. Tests and probes use public synthetic fixtures. Original tests are unchanged in the diff. No production causal claim, persistence/cursor transport attestation, fresh provider84 acceptance or complete backend/worker verdict is made.

The9b content failure and all earlier NOT reports remain preserved. A corrected source needs exact-pin source/controller validation and new required runtime/provider gates; passing667 existing tests is not clearance for this measured P2. B34 remains UNVERIFIED.

**Final exact-pin verdict: NOT_ACCEPTED_SOURCE.**
