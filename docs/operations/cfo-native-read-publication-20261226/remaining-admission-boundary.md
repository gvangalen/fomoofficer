# Remaining admission boundary — measured blocker, no phrase patch

## First demonstrated deviation

A combined Paper-cash READ question with the sentence “Noem ook de laatste BTC-botbeslissing” is preprocessed as `action_polarity=update`, `discourse_act=operation_request`, with no financial execution intent. No create request, pending operation or conflicting trading action is present. The generic single-entity/polarity branch of `_explicit_mutation_operation` returns `update_bot`. The native capability gate consequently declines the READ route before Main chooses any source.

This is a Step 1/admission failure in our software, not evidence that Main chose a wrong tool or produced a bad answer. Four existing variants remain red. They must not be hidden with a legacy-mode flag, skip or a new wording exception.

## Independently reviewed limitation

The mutation classifier returns only an operation ID. Explicit directive branches and its heuristic polarity fallback receive the same `registry_mutation_constraint` label. The native provider catalog contains READ/EVALUATE only; its executor refuses operation/proposal capabilities, and publication admission requires no proposal. There is no existing inert same-Main handoff from that route to the proposal workflow.

Simply ignoring the heuristic veto could admit this READ but also send a genuine heuristically recognized rename into a route incapable of preparing its existing proposal. Opening proposal tools inside READ publication would instead invalidate its capability boundary. Neither is an acceptable small fix.

Security/Architecture independently confirmed this boundary. Investigation of reusing the existing typed operation-selector fallback is pending; no new classifier, handoff contract, proposal capability or production change has been implemented. Actual pending state, direct mutations, financial execution, owner checks and confirmation controls remain unchanged.

## Validation and release consequence

Product source `335cf1500727ca7ea59663744d423392568d8ead` has scoped source clearance for explicit selector preservation. Root's five migrated domain modules plus the two independent native counterpart modules measure 496 passed. The separate two-module migration snapshot `fb912a5b535b0cc9d49dac4650fe43ec06cb7b64` measures 1138 passed / 177 failed; the remaining failures have not all been classified as product defects or obsolete publication expectations.

The earlier real-provider three-question result and worker 18/18 belong to `b7036d9`, not this later source. Fresh final-source runtime validation and canonical full backend are still required. No PR, deployment, live retest or overall acceptance follows from these local results.
