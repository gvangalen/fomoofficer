# Architecture review — clean pin 1ea2aff86fb3db758645a94e47a609af30344217

## Scope

Read-only delta from `de288fc9f` in `cfo-known-context-valuation`, plus relevant existing owner/read/persistence boundaries and new local tests. No source edits, provider calls, DB/protected/production access. Build's 115 targeted tests and running full gates are separate evidence.

## Blocker: an ordinary explicit bot name can still inherit the page bot

`_has_explicit_bot_name` in `finn_v2_responses_front_door.py` (~2152) recognizes `bot genaamd`, `bot met de naam`, English `called/named`, or a quote immediately following `bot`. It does not recognize `mijn BTC-bot heet OnbekendeRobot` or `mijn bot heet OnbekendeRobot`. `_refers_to_open_bot` does recognize these as “mijn … bot”, while `_workspace_bot_plan_selector` rejects only a *known* saved-name mismatch. For an unknown name, it can therefore use the open page bot ID and the new supplemental read, contrary to the intended explicit-name boundary. The new tests cover `bot genaamd OnbekendeRobot` and a quoted name, but not `heet`/a trailing unquoted name. Add a public FrontDoor/controller negative with an unknown named bot in that ordinary syntax and preserve normal owner-name resolution. A page hint must not be a fallback for an unresolved explicit bot name.

## Prior findings addressed

- Named-bot value/cost projection now checks the selected bot's `valuation_available=True`, `valuation_status='available'`, finite nonnegative value and positive quantity. When bot value is unverified it retains registered cost but states value unverified. `verified_paper_asset_positions` uses the same bot-level flag. This closes the de288 valuation gap. The source clock is explicitly a Paper portfolio valuation moment or unknown, separate from read time; it does not certify original purchase/order linkage.
- The supplemental selected-bot read is cached once per FrontDoor turn, its selector/read tools/status are recorded in `workspace_bot_read`, and a failed/partial supplemental read downgrades the combined result to partial. The controller test verifies the missing/partial selected read cannot return the other bot's wrong completed reply. This addresses the prior status/provenance concern. It still adds three possible serial owner-read scopes; final worker/provider deadline behavior remains a runtime gate.
- `_minimal_read_answer` now treats an unavailable selected bot as a scoped `workspace_bot_sources_unverified` clarification, preserving the explicit score pair separately. It no longer puts a different bot's status under “deze bot”. The partial wrapper remains read/evaluate only, keeps original rejection reason, copies delivered text to persisted `clarification.question`, and does not promote incomplete coverage to completed.

## Review limits

The new valuation clause uses the portfolio's `valuation_as_of` as a portfolio source moment, not a proof of the original bot execution time. B34 historical attribution remains UNVERIFIED. Full backend, action, provider, CI and independent live QA were not complete at this source review. No release clearance until the explicit-name blocker is closed and those gates finish.
