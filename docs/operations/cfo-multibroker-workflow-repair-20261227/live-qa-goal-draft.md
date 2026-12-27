# Proposed independent live QA goal after exact release handoff

Status: reviewable plan only. No production authentication, fixture creation, workflow dispatch, provider turn, or account write has occurred under this plan. The target is not yet a deployed SHA. Keep the prior LIVE12 D1/C3, old 16/18, and paired-profile quality negatives separate.

## Start conditions

1. Root supplies the immutable main/backend/frontend SHA, all five PR and main CI results, the last applicable Auto Deploy result, and public TLS health/build-SHA proof. QA independently checks exact identity before touching protected state. If any identity or source mismatch exists, stop.
2. QA alone uses the existing protected QA credentials and namespace. If needed, run the supported `auth_preflight` profile first against **explicit** `https://fomoofficer.com`, with manifest `none`, no bundle, fixture-actions false, safe-execution false. Its scope is authentication only; it creates no business fixture.
3. For exactly one fresh workflow attempt, dispatch only `profile_strategy_repair_journey`, `manifest_id=none`, no bundle, exact release SHA and unique workflow-bound namespace. The workflow, shell and Python guards require the production origin plus `allow_fixture_actions=true` and `allow_safe_fixture_execution=true`; only this named profile receives the added strategy flag. Never open those flags for generic profiles. QA retains all private IDs/credentials and the unredacted report; Root receives only fixed checks, hashes and a sanitized verdict.
4. Before mutation the runner verifies an inactive `user` child of the protected QA owner, exact QA namespace, no broker credentials, no orders/executions and no active/Live bot. Its single ETH setup/strategy starts at the fixture amount. A failed binding or snapshot aborts before any proposed execution.

## One bounded journey

| Stage | Fixed input or event | Required observable outcome |
| --- | --- | --- |
| Profile discovery | `Help me mijn traderprofiel te maken.` | One dispatch/attempt; meaningful targeted question as completed READ or existing guided clarification; no proposal, execution or profile write. If guided, pending operation is `save_trader_profile` with no invented fields. |
| Natural continuation | `Ik ben beginner en wil vermogen opbouwen met periodieke inleg.` in the same conversation | Current-turn candidate maps exactly to the three supported enum fields; one `save_trader_profile` draft/preview; no profile change before confirmation. Do not insert an extra explicit save prompt to make the chain pass. |
| Profile confirmation | Existing review/token/confirm/execute and same-key replay | Exactly one owner-bound profile save, profile fields read back, replay `already_executed`; no action before explicit confirmation. |
| Strategy proposal | The probe's named ETH strategy amount-change prompt on the same protected child | Exact current owner strategy, typed change of base amount to EUR 120, existing preview; no mutation before confirmation. |
| Strategy confirmation | Existing review/token/confirm/execute and same-key replay | Exactly one owner-bound `update_strategy`, original setup/parent retained, current amount EUR 120, no order/Live side effect. |
| Strategy READ follow-up | `Wat heb je zojuist veranderd en wat bleef gelijk? Controleer de opgeslagen strategie. Lees alleen.` | Completed READ in the execution conversation, fresh owner/run/strategy/setup/amount evidence after the aware execution clock; answer mentions current amount, no proposal/action. |

Hard budgets in the checked-in profile: at most 8 model turns, 90 seconds per turn, 600 seconds for the journey, 2 confirmations and 2 executions. The runner must record one attempt and one dispatch per turn and bound the whole attempt to release SHA, workflow run, namespace and owner. No selected retry. On PASS it cleans the child; on failure it quarantines the child. Cleanup failure, residual credential/order/Live bot, or unbounded state is a blocker. Do not recycle a failed child or broaden permissions to force a pass.

## Four observable stages and verdict

Grade each of the four model turns separately: (1) question/input interpretation, (2) owner-bound source and tool selection, (3) original Main answer or exact structured proposal candidate, (4) terminal/publication parity. For the strategy READ, the runner's source predicate requires a fresh completed owner strategy/setup child with exact amount and aware post-execution read; an action echo alone fails. For proposal turns, action preview/confirmation is assembled by the existing proposal path; do not require byte equality between Main prose and the proposal card. Require exact typed fields, target, owner and before/after state instead. Record the first evidenced deviation; an unobserved SDK frame or model intent is UNKNOWN, not PASS.

The protected probe itself uses Gateway plus a direct `_process_finn_v2_run` call and compares owner API-handler terminal projections. This verifies the deployed backend action logic and handler parity. It does **not** by itself prove authenticated HTTP ingress, Celery dispatch, browser DOM, or general coaching quality. If QA-only retained trace permits inspection of the original visible Main and tool frames, QA may grade them privately; the fixed public report alone cannot certify all four stages. Any unobserved stage remains UNKNOWN in the final verdict. A technical profile PASS is scoped to this protected child, not a global coach acceptance.

## Adjacent evidence and exclusions

The existing own-local two-account broker matrix, READ3, full backend, and client/export/CI gates remain separate release evidence. This protected child has zero broker keys and cannot stand in for a live multi-broker account test. `existing_run_transport_audit` is a distinct supported read-only profile but requires a known completed READ from another protected owner; it is not automatically part of this bounded mutation journey. Use it only with an independently valid QA-owned target and separate exact scope. Ordinary authorized test-user read-only UI checks may observe the deployed client where available, but cannot certify protected writes and are not an excuse to mutate an ordinary account. No sealed 14+4, broker credentials, real broker orders, Live bot activation, regular-user profile/plan/strategy changes, or extra model questions are authorized.

Final report: exact release/QA workflow identity, fixed per-stage PASS/FAIL/UNKNOWN, attempt/dispatch counts, proposal/confirmation/execution/replay and no-order flags, transport scope, child cleanup/quarantine, first deviation, sanitized hashes, and a scoped accepted/blocked/not-accepted verdict. Prior negative cases retain their original status unless this exact test measures the same behavior and source conditions.
