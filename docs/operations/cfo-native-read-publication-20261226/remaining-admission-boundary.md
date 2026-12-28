# Remaining admission boundary — measured blocker, no phrase patch

## First demonstrated deviation

A combined Paper-cash READ question with the sentence “Noem ook de laatste BTC-botbeslissing” is preprocessed as `action_polarity=update`, `discourse_act=operation_request`, with no financial execution intent. No create request, pending operation or conflicting trading action is present. The generic single-entity/polarity branch of `_explicit_mutation_operation` returns `update_bot`. The native capability gate consequently declines the READ route before Main chooses any source.

This is a Step 1/admission failure in our software, not evidence that Main chose a wrong tool or produced a bad answer. Four existing variants remain red. They must not be hidden with a legacy-mode flag, skip or a new wording exception.

## Independently reviewed limitation

The mutation classifier returns only an operation ID. Explicit directive branches and its heuristic polarity fallback receive the same `registry_mutation_constraint` label. The native provider catalog contains READ/EVALUATE only; its executor refuses operation/proposal capabilities, and publication admission requires no proposal. There is no existing inert same-Main handoff from that route to the proposal workflow.

Simply ignoring the heuristic veto could admit this READ but also send a genuine heuristically recognized rename into a route incapable of preparing its existing proposal. Opening proposal tools inside READ publication would instead invalidate its capability boundary. Neither is an acceptable small fix.

Security/Architecture independently confirmed this boundary. The existing typed operation-selector fallback does not resolve it within the same Main turn: the heuristic returns before that fallback, and the fallback performs a separate structured-provider call. Moving it before native entry would add another provider/classification phase and change the route/lifecycle. It is not an existing inert handoff. No new classifier, handoff contract, proposal capability or production change has been implemented. Actual pending state, direct mutations, financial execution, owner checks and confirmation controls remain unchanged.

## Validation and release consequence

Product source `335cf1500727ca7ea59663744d423392568d8ead` has scoped source clearance for explicit selector preservation. Root's five migrated domain modules plus the two independent native counterpart modules measure 496 passed. The separate two-module migration snapshot `fb912a5b535b0cc9d49dac4650fe43ec06cb7b64` measures 1138 passed / 177 failed; the remaining failures have not all been classified as product defects or obsolete publication expectations.

The earlier real-provider three-question result and worker 18/18 belong to `b7036d9`, not this later source. Fresh final-source runtime validation and canonical full backend are still required. No PR, deployment, live retest or overall acceptance follows from these local results.

## Preserved test checkpoint

The delegated two-module migration is paused cleanly on `d39cd0c258c613350a8ed73dd90ced53f3e58f88`, not integrated into the primary worktree. Its final five score-choice cases pass with the original clarification question supplied through the same owner-visible `model_message` shape as the real preparation flow. A wrong Main choice remains an honest EUR-source/quality-negative witness, not a software rebind to USDT; a no-read answer remains ungrounded. The earlier full two-module 1138/177 measurement is retained, not relabeled by this focused five-case result. More migration is deferred until the admission design is resolved to avoid repeated changes to tests around an unsettled route.

Independent QA also reproduced Root's separate seven-module result: 496 passed, log SHA256 `cb95bf7295f482cbba21c977abed1ed3ac89b634cfce7d092cdab37eb7e252ad`. It cleared only that test migration, not answer quality or the admission boundary.

Independent QA reproduced the five `d39cd0c` score-choice cases as well, log SHA256 `40bd6a0de5485b06d17af724ff5dee560ae228730e57c02320ed643d358ec9b5`. Scope limitation: these fixtures manually construct `model_message`; they do not prove the production owner-bound predecessor loader or close the existing red source/admission witnesses.

Final two-module checkpoint run on `d39cd0c`: **1143 passed / 173 failed**, 430 warnings, 68.65s, log SHA256 `76a1885f28816a4d5063534f8dabf27e43499fc974ecc7571545253ef1a91138`. Both worktrees are clean and all delegated runners are stopped. This supersedes the earlier snapshot as the latest measured inventory, without changing its red verdict or claiming that all remaining failures are product defects.
