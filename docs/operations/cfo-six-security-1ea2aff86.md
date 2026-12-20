# Security source review — 1ea2aff86fb3db758645a94e47a609af30344217

## Verdict: NOT CLEARED

The selected-bot valuation defect from `de288fc9f` is repaired in the reviewed source. A separate P2 identity gap remains: ordinary explicit bot-name wording can still inherit the open page's bot ID. This can attach facts from a different owner bot to the user's named bot question.

## P2 finding: explicit unknown bot names still inherit page bot

`FinnResponsesFrontDoor._has_explicit_bot_name` recognizes `bot genaamd`, `bot met de naam`, and a directly following quote, but not common forms `bot heet X` and `bot met naam X`. Public pure-function repro:

```text
Mijn BTC-bot heet OnbekendeRobot. Waarom wijkt zijn score af?
  _has_explicit_bot_name = False; _refers_to_open_bot = True

Ik bedoel mijn bot met naam OnbekendeRobot.
  _has_explicit_bot_name = False; _refers_to_open_bot = True
```

On `/bot`, `_workspace_bot_plan_selector` then accepts the page's owner bot ID when the unknown name is absent from the owner's saved-object list. The page bot can be read and used as the named subject. The known/unknown explicit-name boundary needs these forms (and direct owner-scoped controller regressions), or an equivalent whole-request name proof that prevents page fallback. Existing tests only cover `genaamd` and directly quoted names.

## Other checks

- Confirmed clean pinned HEAD and `git diff --check`; reviewed the three changed service files, tests, and existing owner-scoped workspace selector. Ran the two new public context test modules: **36 passed**.
- Replayed both previously found valuation negatives. `known_read_facts` now omits the selected bot's euro value and valuation moment unless its own `valuation_available is True` and `valuation_status == 'available'`; registered cost remains separately labelled. `verified_paper_asset_positions` now also requires both bot-level signals.
- The supplemental selected-bot read is still gated to read-only turns and the existing owner resolver. Its result is cached per FrontDoor turn, and combined status becomes partial on a failed supplemental read. The partial answer preserves the original rejection and does not create action permission.
- No other confirmed cross-owner, trade-execution, or source-clock bypass was found in the scoped delta.

## Limits

No product edits, provider, protected fixtures, production, DB, shared runtime, or broker actions. Source review is not the independent content verdict. Build's later backend/worker gates were not independently checked here.
