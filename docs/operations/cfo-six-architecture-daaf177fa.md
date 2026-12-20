# Read-only Architecture review — daaf177fa19582591a92fd403d82d2d53a1bbc1d

Scope: clean application diff from 0da39daee in `cfo-known-context-event-window`, the earlier B18/B26/B27 failure paths, new targeted tests, and existing repository schema/adapter contracts. No source/test edits, production or protected access, provider calls, or release acceptance. I repeated three small pure-helper/controller probes with local synthetic rows; Build's 243 affected test passes were not repeated.

## Prior findings addressed
- The B18 same-ID score-band conflict is closed for direct setup reads. My retained synthetic trace emits the 90–100 inventory band when direct same-ID setup agrees and omits the band when its lower bound is 45. The parent ID can remain visible without arbitrarily choosing a disputed limit.
- `_paper_inventory_parent` receives the whole Paper portfolio before identity filtering. The B18 partial parent projection now checks all same bot-ID child observations before selecting a strategy or operational mode, so a second contradictory child cannot disappear.
- `bot_ledger.ts` is `TIMESTAMP WITHOUT TIME ZONE` in the repository bootstrap; new writers explicitly store UTC naive timestamps. The repository converts ledger `last_ts AT TIME ZONE 'UTC'` for comparison with TIMESTAMPTZ bounds, and keeps execution record creation separate. Changing the SQL-string test from `e.created_at` to the ledger event is a legitimate behavior assertion; owner, market, limit, and unknown-pair checks remain. Adapter flags the legacy naive-clock zone as unverified. Missing ledger event time stays unknown.

## Remaining blocker: completed stop claim can contradict the caveat
The outer `_minimal_read_answer` at `backend/services/finn_v2_run_service.py:2131–2155` removes sentences only if they contain `stop*` or `bescherm*`, then appends the canonical uncertainty. This cannot establish that the retained prose makes no active-protection claim. Local pure controller repro with B27 owner rows and a completed inner renderer returning `Je bent automatisch gedekt door een verkooporder.` yields **completed** text containing that sentence followed by `Deze bronlezing bevestigt geen automatische stopbescherming.` The existing `supported` and turn-contract checks accept both together. The three new tests cover only `stoporder`, `beschermd`, and `stop` variants.

This is a structural issue with preserving arbitrary prose, not a request for more synonyms. For a current-position stop question with no owner-bound active-order source, project a wholly source-bound typed answer using the already verified plan/position evidence and canonical stop uncertainty, or fail closed with one directed question. Do not retain unsupported original stop/protection advice. Run the existing full fact/time/entity/price/turn checks on that complete answer. A positive control should still preserve a verified active order if a future read contract actually supplies one.

## Limits
The source review does not establish full backend, worker, provider, CI, deployment or independent live QA acceptance. Earlier failed pins remain historical evidence. B34 historical attribution is still unverified.
