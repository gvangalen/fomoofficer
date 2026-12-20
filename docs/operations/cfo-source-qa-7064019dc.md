# Independent incremental source QA: 7064019dc

## Verdict And Identity

**NOT_ACCEPTED_SOURCE: one new P2 in the singular source-field repair.** The retained filtered-prior-inventory rejection and the exact c832 UTC/CET claim are repaired in diagnostic controller/source probes on this pin. The new clock repair can also rewrite a quoted stored profile goal and deliver the altered text as if it were the original stored value. Green tests do not close that data-attribution boundary.

Independently verified clean HEAD `7064019dcc685b94d113a62155556b95b78241c9`, branch `codex/cfo-scoped-prior-position-proof-20261220`, `/Users/gvangalen/.codex/worktrees/cfo-scoped-prior-position-proof/fomoofficer`. Complete product/test delta from `9e43f69fcdddb735003eb19373236de244a1a5b1` reviewed, including surrounding source verification, repair and parent-proof callers. Scope remains read-only local source QA; no official live QA or release acceptance.

## P2: A Quoted Stored Goal Is Treated As A Mutable Score-Source Field

References: `backend/fomoofficer-backend/backend/services/finn_v2_source_moment_claims.py:1409` new standalone singular-field scan; `finn_v2_run_service.py:2899` caller of `repair_score_source_clause`. Splitting on sentence punctuation/newlines can place an entire apparently standalone `De indicatorbron ...` sentence INSIDE an attributed quote. The new scan does not prove that the matched span is outside quoted user/entity data. Its post-verification proves the replacement clock against score evidence, not the truth of the still-visible `Je opgeslagen portefeuilledoel is ...` attribution.

Independent full-controller reproduction, using only existing public synthetic fixtures in memory:

```python
from copy import deepcopy
from types import SimpleNamespace
import json
from test_cfo_score_temporality import score_evidence
from backend.services.finn_v2_run_service import _minimal_read_answer

q = 'Wat is de BTC/USDT-score? Lees alleen.'
goal = 'Rustig handelen. De indicatorbron dateert van 17 december 2026 om 01:00:00 UTC.'
rows = list(deepcopy(score_evidence()))
rows.append(dict(scope='read_profile', status='completed', data=dict(
    has_profile=True, portfolio_goal=goal,
    trader_profile=dict(trader_types=['swing_trader'],
        risk_profiles=['conservative'], primary_timeframes=['4h']))))
raw = ('De laatst beschikbare BTC/USDT-score was 41,7. '
       'Je opgeslagen portefeuilledoel is ' + json.dumps(goal, ensure_ascii=False) + '.')
prepared = SimpleNamespace(locale='nl', previous_response=None, proposal_analysis=None,
    response=SimpleNamespace(text=raw,
        tool_trace=({'result': {'results': rows}},),
        uses_previous_response=False, turn_contract=dict(question=q, targets=[])))
answer = _minimal_read_answer(message=q, prepared=prepared,
                             user_time_zone='Europe/Amsterdam')
```

The original model draft quotes the actual source field EXACTLY, in ordinary JSON-quoted single-line formatting. This is data, not an instruction to the assistant or a claim that the user's goal timestamp is a verified market observation.

Observed **completed / reason None**:

> De laatst beschikbare BTC/USDT-score was 41,7. Je opgeslagen portefeuilledoel is "Rustig handelen. De oudste indicatorbron voor BTC/USDT: 2026-12-17 01:00:00 CET.". De oudste indicatorbron voor de laatst beschikbare BTC/USDT-score is van 2026-12-17 01:00:00 CET.

The numeric score/source time in the replacement is attested, but that is NOT the stored `portfolio_goal` string. The profile field itself was not changed; the delivered answer falsely attributes newly generated wording to it. Direct `repair_score_source_clause` yields the same altered quotation. A multiline literal quoted goal also reproduces through the full controller, so protecting only the current clause's first/last character would not establish quote ownership. A JSON-escaped multiline control instead falls back to the factual score summary; that is not a waiver for the completed single-line and literal-multiline failures.

Expected: source-clock correction must not rewrite quoted stored user/entity text. It may preserve the literal as attributed data or omit irrelevant profile text and use an ordinary source-bound answer, but must not retain a false `opgeslagen ... is` attribution after altering its contents. Keep the existing source/entity/profile/price/cost/turn checks and exact source-field repair constraints. This is an independently delivered local-controller failure, not merely a pure-helper gap or a claim of a production incident. No execution/auth/owner hard failure is inferred.

## Intended Repairs Rechecked

- **Filtered prior proof closed in an actual-source diagnostic:** reused the immutable public 2b `position_value_not_cost` prior/current tool projections unchanged, including prior complete SOL/USDT-filtered inventories. With an explicitly reconstructed consistent owner/conversation/verified-parent wrapper and the REAL current `build_turn_contract`, `_minimal_read_answer` now completes `portfolio_value_cost_projected`. It names the correct bot, last-calculated8, registered cost10 and distinct valuation02:56:09CET/retrieval02:58:20CET. No prior filter metadata was relabelled. This is not a fresh provider gate or persisted prepared-state attestation.
- `allow_scoped_inventory=True` is private and used only when independently selected prior setup/bot IDs are present. Current inventory still uses the default global proof. The helper requires complete/count/list/schema, exact declared filter values matching the selected subject AND all inventory members, and the same parent/linked children. No metadata rewrite is present in the implementation. Other/unknown/missing/boolean scope metadata and asset-scoped portfolio reads are covered by the targeted negatives.
- Whole prior/current snapshots, selected bot-ID uniqueness, prior/current exact pair/quote/market, owner/conversation/immediacy and current-parent postchecks remain. No new default plan, tool, permission, action or business write path was added.
- **Exact immutable c832 clock replay:** `/tmp/cfo-score-band-quality-c83214ef7.json`, `pair_choice_first_turn/2` actual terminal answer/tool projections. `repair_score_source_clause` replaces only the wrong standalone `03:46:31 UTC` body field with attested `De oudste indicatorbron voor BTC/EUR: 2026-12-20 03:46:31 CET.`; the rest of the advice and correct footer remain. `current_source_moments_supported` returns true. This closes that exact unquoted example only, not the quoted-data case above or all provider content failures.
- Joined source-field/advice control (`..., koop daarom nu bij.`) is not normalized by the new field rule. Existing tests also retain wrong/missing question pair, two markets, another answer pair, component field, two fields, historical question and unavailable-source negatives. A generic singular source may denote a real contributing observation; plural/all-component claims still require actual common component times. These source-set semantics were inspected rather than interpreted as a permission to call old components newly current.

## Independent Validation

Ran eleven existing modules on this exact clean source using `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings`:

1. `test_cfo_ordinary_source_recovery.py`
2. `test_cfo_position_plan_parent.py`
3. `test_cfo_saved_score_condition.py`
4. `test_cfo_score_temporality.py`
5. `test_finn_coach_evidence_plan.py`
6. `test_cfo_coach_fact_boundaries.py`
7. `test_finn_guided_read_recovery.py`
8. `test_finn_v2_responses_tool_runtime.py`
9. `test_finn_v2_verified_turn_context.py`
10. `test_finn_v2_source_moment_claims.py`
11. `test_finn_v2_lineage_contract_responses.py`

All paths under `backend/fomoofficer-backend/backend/tests/`. Result **2434 passed,332 warnings,55.69s,exit0**. This explicitly listed selection differs from Build's separate2641 total; that other total is not claimed independently reproduced. Additional original-source and adversarial controller probes are separate from pytest. QA added/changed no product or test files, assertions, thresholds, skips or public matrix cases.

## Separate Content Verdict And Limits

Completed immutable 9e ALL78 review: **NOT_ACCEPTED_LOCAL73/78**, raw68/78 unchanged, five failed turns/four P2 groups. Report `/tmp/cfo-provider-all78-9e43f69fc-qa.md`, SHA256 `e2ea4d13531539d4f87d71fc9601f648ad30b59f2862537949eadb936ce372fd`. The later filtered-prior repair does not retroactively accept its failed value/cost turn. Other actual plan-context losses identified there are not claimed repaired by this narrower source delta. Earlier 07d/9e/c832 source/content/live reports remain retained.

No DB query, provider request, new business fixture, protected/sealed data, authentication/transport runner, browser/production access, deployment or new agent. In-memory fixtures are public local source tests, not persisted account changes. Worktree remained clean. Full backend/provider78/worker and end-to-end loader/persistence/cursor/transport validation remain separate pending evidence; no release or live acceptance is issued.
