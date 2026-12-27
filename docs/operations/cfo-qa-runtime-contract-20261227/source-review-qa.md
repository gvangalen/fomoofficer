# Independent QA source and pre-execution review

## Source `131f6f60e16ff9e1d96529e0eb5fcc4398ac4a47`

Scoped source **CLEAR**. The saved owner-scoped `decision_curve` column is included in the existing-state merge for a sparse strategy update. Explicit request fields retain priority; explicit `None` for a custom curve remains HTTP 400. Independent `test_strategy_service.py` and `test_finn_v2_action_adapter_registry.py`: **51/51 passed**. No coach, model, proposal, or confirmation behavior changed in this delta.

The earlier source936 whole local journey failed at first strategy execution and remains a retained negative. The source131 whole local journey subsequently reached both executions, replays, and a fresh strategy read, but failed its transport parity check and also remains a retained negative.

## Source `4a236a1665dbaa4a0b401e3e5be2d4145e8698cb`

Scoped source **CLEAR**. The protected journey parity helper now compares SSE JSON to `polling.model_dump(mode="json")`, matching the FastAPI response-model wire. Owner-bound handlers, one-event requirement, terminal status, event name, and full-envelope equality remain strict. A minimal real FastAPI response-model test verifies UTC `Z` parity and rejects an altered `error_code`. Independent journey, strategy service, and action-adapter modules: **71/71 passed**. The source131 failure was linked by a separate SELECT-only diagnosis to UTC timestamp representation; the earlier negative result remains unchanged.

## Final source4a local profile bundle

Outside-repo bundle at `/Users/gvangalen/.codex/artifacts/cfo-qa-runtime-validation-20261227/wire-parity-4a236a16`: outer SHA256 `b2e493851feeef35f79367ee17f0afe30032ed83e72c740534070a0927265b32`; driver SHA256 `ad48c5489171e613906ead6b4567fdb2c7551fe5982110443b8088dd89f0ea1b`; fence SHA256 `9e5e6ce8528cabe20dd02ff39206853a3144de8d3a4a59f97553dd432005c156`. Delta from the reviewed source131 bundle is limited to exact source/worktree/artifact pins, fresh one-shot run/namespace/queue, and guarded Redis DB 6/7. Independent pinned-image offline tests with `--network none`: **11/11 passed**. PREEXEC verdict: **NO_BLOCKER**, conditional on the launcher’s own resource and identity guards at `prepare` and a separate frozen proof check before `execute`.

These are source and PREEXEC results, **not runtime or release acceptance**. QA did not start `prepare`, `execute`, a provider call, or a new protected journey in these reviews. The full backend, fresh complete local journey, CI/deployment identity, and independent live QA remain separate gates.
