# Active user goal — profile/strategy workflow repair plus complete multi-broker release

The user explicitly requests structural repair of the two failed workflows, no after-generation answer rewriting, then full validation/deployment of the multi-broker combination and independent QA retest. This is a new authorized cycle, not an automatic restart from a negative verdict.

## Exact starting point and roles

Start from preserved peer clean tip02b50698bbab73ef2318ae42681c7addc52b0368, whose tested application is a1969276b9cb265d95bbd70ade079c972c27d572 (backend ad08d6ed72fdb8d6afc862016ac4ecd792300a4c). It combines the authorized multi-broker source183 with definitive main4111ba28a47ed20306bc55e18e3b8435e54453b4. Fresh remote main remains4111. The old primary checkout is historical and has extensive unrelated uncommitted changes; use this isolated new worktree and actual fomoofficer paths/scripts, leaving that checkout and peer worktrees untouched. Peer confirms no concurrent source/runtime/release activity and releases the main/deploy slot.

Build implements one coherent local batch; existing QA independently reviews and retests; existing Security and Architecture independently assess boundaries. Reuse agents. Only this goal is active. The peer's prior goal and every negative checkpoint remain historical evidence, not current acceptance.

## Proven failures and required diagnosis

1. Profile discovery returns proposal_handoff_action_route_unverified: after native Main chose the registry proposal workflow, the shared reentry yielded no verified matching proposal analysis. The deeper reentry choice was not captured in the old run; do not guess a provider cause. Separately, pending save_trader_profile/profile_fields receives valid structured model candidate fields, but the generic is_slot_turn path discards them. The persisted state has NO onboarding_profile_discovery flag. Preserve the specialized free-text onboarding policy where actually active, but repair the ordinary structured pending-input contract without question/word-specific extraction rules.
2. Strategy followup selects the correct previous_confirmed_action tool while also supplying a named strategy reference copied from the preceding action. The strict exclusive-selector guard properly refuses before owner read, and the workflow then fails to recover. Preserve that guard. Make the model-facing source/selector contract unambiguous and structurally incompatible where appropriate; do not silently strip competing identity, guess names/amounts/quotes or permit wrong-owner/parent reads.

Use the declassified failed-case handoff in retained-triage.md. Reproduce in own normal synthetic fixtures, capture actual SDK request/tool choice/result/original answer only when needed to close the missing diagnosis. No peer private runtime config, credentials, datasets, QA keys/private exports or sealed holdout. Use only a trusted development-provider key loader in RAM. No selected retries or changed questions to turn a red run green. Root prepares an isolated DB/Redis/worker/API distinct from the peer's stopped stack.

## Structural requirements

OpenAI understands and extracts the trader's intended question/input. Server code supplies owner-bound verified facts, typed read/action/slot contracts, fresh state and safe execution. Do not add postgeneration semantic/prose replacement, model/asset/name/question regex exceptions, or a relaxed assertion/guard. A valid model input is a draft candidate, never proof of saved state or permission to execute. Preserve owned session/conversation/run, pending-operation identity, contract/version/source, explicit preview/confirmation, execution/replay, denial/readonly and trade-term protections. Reuse the registry and existing proposal workflow rather than introducing a second action engine.

## Multi-broker scope and production boundaries

Carry the already authorized owner-bound Bitvavo EU/Bybit EU account, credential-generation, portfolio/history, fixed bot-account and recovery/reconciliation feature from the preserved combination. Preserve owner-only broker field exclusions from generic assistant mutations, Paper isolation, stable account/version/region, no legacy Bybit global-route fallback for EU keys, existing Bitvavo history/performance epoch, and zero double counting.

All original cutover/rollback gates remain: no Live pilot; exactly empty protected/API/worker pilot grants, otherwise fail closed; validate/stop all declared writers before migration; block non-Paper orders without proven terminal state (including null/unknown); unknown inventory is not zero; pause legacy active Live bots lacking proven account identity rather than guessing; verify final schema before writers start. Record actual aggregate cutover counts. After persisted identity cutover do not restart incompatible legacy fcbb code: preserve schema and use broker-aware forward repair. No real key attachment, Live order, withdrawal, transfer, conversion or derivatives is authorized. Real EU account/instrument permissions and stable measured server egress remain unverified requirements before using a real key.

## Complete gates before one release

- Reproduce/repair both failures and cover adjacent generic domains/negative owner/operation/slot/identity/market/readonly/confirmation cases. Independent QA, Security and Architecture source clearance before final runtime gates.
- Full canonical backend with the actual explicit own PostgreSQL opt-ins, with all skips classified. Do not describe separately run PG opt-ins as one full pass.
- Complete fresh worker-driven real-provider action18 including discovery→pending profile input→explicit save/confirmation/replay and confirmed strategy update→fresh exact strategy/parent/current amount. One immutable complete attempt after coherent fixes, not selected green retries. Actual SDK trace required for any still-unproven reentry claim.
- Fresh complete own HTTP→Redis→worker→SQL multi-account binding/execution/duplicate/uncertain-state/safety matrix with broker doubles; real-provider generic multi-broker READ3 with Main/publication and polling/SSE parity, no domain action. Real OpenAI only; no real broker or protected fixture.
- All seven web and six mobile canonical gates and production web export on the combination. Bundles are not native/device acceptance.
- One final candidate/PR, all five exact-head CI jobs, exact main merge composition, final mainCI and LAST AutoDeploy. Build then verifies only public TLS health/build SHA/availability, never a protected or ordinary authenticated production smoke.

## Independent QA after exact deployment

QA defines and freezes the exact retest dataset/permissions before execution using the existing supported runner/UI contracts, focusing on repaired profile/strategy workflows and multi-broker Portfolio/binding/Paper/Live read boundaries. Existing protected QA fixture operations may be proposed only within already supported safe per-run permissions; no ordinary-user profile/strategy/bot/account/key changes or actual broker actions. Build does not inspect the protected fixture/manifest or invoke its runner. If a necessary supported fixture operation/permission is unavailable, QA reports the concrete gap; do not invent commands or borrow an ordinary account for writes.

The preceding ordinary LIVE12 BLOCKED/10 of12, D1 full-pair parameter error and C3 unverified invocation/no-order warning remain separate unresolved findings. This goal does not automatically repair or relabel them or the old paired-profile4/6; any overlapping regression must be reported honestly. Do not claim general coaching acceptance from technical gates. Finish the agreed safe QA matrix despite content failures, grade the four observable stages and first proven deviation, publish one scoped verdict and preserve unknown evidence as unknown. No new automatic Build/QA cycle follows the verdict.
