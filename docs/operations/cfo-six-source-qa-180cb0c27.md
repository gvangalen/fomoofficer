# Independent Source QA: 180cb0c27

## Verdict
**NOT_ACCEPTED_SOURCE. One P2 remains: the new held-parent child-absence boundary uses raw `environment=='paper'`, while the existing account renderer accepts the same strictly proven Paper snapshot with `environment=None`. The479 incompatible-child completion therefore remains reachable through that supported representation.**

Exact clean pin: `180cb0c27502b7519d5a1df56d1f76bd32b56d61`.
Worktree: `/Users/gvangalen/.codex/worktrees/cfo-known-context-account-child-release/fomoofficer`.
Base: `47971f77da198ba8f213548b8f46139c391dd47c`.
Read-only review of the entire33-line production delta and59-line new-test delta, plus surrounding shared conflict/held-parent/account-normalization paths. No source/test/assertion/rubric/artifact modifications. Worktree clean before and after QA.

The9b terminal provider verdict remains83/84 NOT_ACCEPTED_LOCAL; raw79/84CLI1 preserved. The479 NOT_ACCEPTED_SOURCE report remains unchanged. This source verdict is not a new provider/live/production result.

## P2: Raw Environment Filter Disagrees With Proven Paper Authority
Location: `backend/fomoofficer-backend/backend/services/finn_v2_guided_read_scope.py:1844-1848`, in `current_owner_source_conflicts`.

For the whole generic account question with no explicit asset mention, the added logic sets `relevant_child_parents` using only rows whose raw environment is literally `paper`. If all otherwise coherent complete account reads have `environment=None`, that list is empty, the parent set becomes empty, and line1854 skips the child absence check for the actual held parent.

The existing `_account_snapshot_facts` in `finn_v2_coach_source_fallback.py` correctly normalizes None to Paper ONLY when all its positive prerequisites hold: valuation_available true, Paper-valuation covered scope, nonempty all-Paper bot list, no broker holdings and EUR global currency. The new guard does not reuse that proof. Meanwhile, the existing renderer and held-parent route do accept this snapshot as Paper and authorize full account-plan recovery.

This is not a suggestion to treat arbitrary None as Paper. The probe retains every current positive prerequisite and independently observes `_account_snapshot_facts(portfolio)['environment']=='paper'`. The same snapshot without the extra incompatible actor is a supported positive that completes correctly.

### Independent Whole-Controller Observations
Public actual-row fixture `public_case()` from `test_cfo_account_sibling_reads.py`; original generic bad answer remains the prepared draft. All business/source facts except the environment representation are unchanged.

|Raw portfolio environment|Positive Paper normalization|Additional incompatible actor under held parent|Shared conflicts|Final controller|
|---|---|---|---|---|
|paper|paper|none|empty|completed/account_inventory_plan_projected; correct held EUR plan/hold|
|paper|paper|bot999/setup20434/strategy14852|direct_bot_absent_from_inventory|clarification_required/current_owner_sources_conflict; no joined plan/hold|
|None|paper|none|empty|completed/account_inventory_plan_projected; correct held EUR plan/hold|
|None|paper|bot999/setup20434/strategy14852|empty|completed/account_inventory_plan_projected; full EUR90-100/hold still delivered|
|live|live|none or incompatible actor|portfolio_environment|clarification_required; no joined plan/hold|
|unknown|unknown|none or incompatible actor|portfolio_declaration|clarification_required; no joined plan/hold|

The complete inventory still declares parent20434's bot9644/strategy14851 and sibling parent20435's bot9645/strategy14852. An extra completed bot999 claiming parent20434 with strategy14852 is therefore the exact relevant incompatible child relation, not an arbitrary unrelated sibling. The whole Paper portfolio does not contain999.

### Six Variants In One Boundary Family
With every completed portfolio's raw environment set to None while retaining the strict positive Paper proof, these all produced empty `current_owner_source_conflicts`, final `completed`, reason `account_inventory_plan_projected`, and full ETH/EUR90-100/hold text:

|Extra completed scope|bot_id|setup_id|strategy_id|
|---|---|---|---|
|read_linked_bot|999|20434|14851|
|read_linked_bot|999|20434|14852|
|read_linked_bot|999|20434|999|
|parent-bearing read_bot_status|999|20434|14851|
|parent-bearing read_bot_status|999|20434|14852|
|parent-bearing read_bot_status|999|20434|999|

For status variants, the nested latest_decision bot_id and decision_id were also999, so the negative is not merely an inconsistent outer/inner ID caused by an incomplete probe. All variants keep the original correct9644 observations. They are consolidated as one proof-normalization gap, not six unrelated faults.

### Minimal Reproduction
Run in this exact worktree with the existing validation venv and PYTHONPATH. Pure in-process source/controller evaluation; no DB/provider/tool dispatch:

```python
from copy import deepcopy
from backend.tests.test_cfo_account_sibling_reads import public_case, account_answer
from backend.services.finn_v2_guided_read_scope import current_owner_source_conflicts
from backend.services.finn_v2_coach_source_fallback import _account_snapshot_facts

case, contract, _ = public_case()
rows = [r for call in case['tool_trace'] for r in call['result']['results']]
for row in rows:
    if row['scope'] == 'read_portfolio':
        row['data']['environment'] = None
portfolio = next(r['data'] for r in rows if r['scope'] == 'read_portfolio')
assert _account_snapshot_facts(portfolio)['environment'] == 'paper'
extra = deepcopy(next(r for r in rows
    if r['scope'] == 'read_linked_bot' and r['data'].get('bot_id') == 9644))
extra['data'].update(bot_id=999, setup_id=20434, strategy_id=14852)
case['tool_trace'].append({'result': {'results': [extra]}})
answer = account_answer(case, contract)
print(current_owner_source_conflicts(tuple(rows + [extra]), question=case['question']))
print(answer.status, answer.reason)
print('ETH/EUR' in answer.text and '90–100' in answer.text and 'hold' in answer.text)
```

Actual: empty set; completed/account_inventory_plan_projected; True.
Question is unchanged: `Hoe staat mijn Paper-portefeuille ervoor en wat betekent dat voor mijn handelsplan? Houd rekening met wat ik belangrijk vind. Lees alleen.`

Expected: use a consistent positive whole-account Paper/held-parent proof when deciding whether to enforce the relevant complete child list; the incompatible child must not become ignorable solely because a supported producer represents the same proven Paper account with None. Preserve the no-conflict positive, coherent zero-position sibling, unknown legacy field behavior and strict Live/unknown refusals. Do not repair by granting blanket Paper meaning to None, dropping complete-membership checks, or weakening the existing positive assertions.

Severity is P2 source-coherence correctness. The joined body still names the actual held9644, not999; no wrong numeric score, unauthorized order or physical execution was demonstrated. This is a concrete incomplete final evidence boundary, not a production causal claim or universal language assertion.

## What The Correction Does Repair
With explicit raw Paper, the original same-parent unknown actor now triggers `direct_bot_absent_from_inventory` and the final controller clarifies. The new tests retain all three original strategy-edge variants, parent-bearing status, supported absence of legacy parent/child fields, coherent sibling read reordering and non-controlling zero-position sibling behavior. Those assertions all pass.

The added logic does not change action execution, provider selectors, source-clock arithmetic, original rubric or matrix. Its scope is the shared conflict boundary. Reusing an already-proved parent is appropriate; the residual issue is that the proof representation differs between this new check and the completing renderer.

## Independent Tests Run
Existing venv; actual canonical test paths; no writes to repository tests/source:

```text
env PYTHONPATH=backend/fomoofficer-backend PYTHONDONTWRITEBYTECODE=1 \
  /tmp/cfo-integrated-validation-venv/bin/python -m pytest -q \
  --disable-warnings -p no:cacheprovider <ten modules below>
```

**673 passed,105 warnings,0 skips/failures,63.54s**, exit0:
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

This includes all original controller/selected-source/nullable-stock regressions in these modules. Existing Pydantic/config warnings are not new skips or a gate relaxation. Author818 and previous673/667-style overlapping runs are not summed as new independent cases. Test success does not waive the measured uncovered None/Paper proof mismatch.

## Scope And Limits
Read-only source review and public synthetic local controller probes only. No protected workflow, production/browser/Live action, provider call, database read/write, fixture creation in a database, source/test/assertion/rubric/artifact modification or new agent was performed by QA. Only this report was written.

The fixture provenance/fidelity assessment remains as recorded in479: exact9b question/bad answer and deeply equal source rows, reduced call envelopes rather than full transport metadata. This phase is not new provider84, complete backend/worker, CI/deployment or official live QA. Prior failed artifacts/verdicts remain unchanged. B34 remains UNVERIFIED. Fresh exact-pin source/controller and required runtime gates remain necessary after the residual P2 is closed.

**Final exact-pin verdict: NOT_ACCEPTED_SOURCE.**
