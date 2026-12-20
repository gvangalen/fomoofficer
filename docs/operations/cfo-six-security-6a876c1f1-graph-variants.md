# Additional read-only Security/Architecture probes — 6a876c1f1c2a77e863f4aa4765bc056b78901642

All probes use the public `cfo_generic_owner_covering_read_context.json` fixture, owner 7, the original question and the actual `_minimal_read_answer` controller. No repository edits, protected QA, provider, broker or production actions. In every unsafe case listed below, `ordinary_coach_recovery_subject` refuses or does not certify the altered relation, `current_owner_source_conflicts` is empty, and `_minimal_read_answer` returns **completed joined advice** beginning `Wacht met bijkopen volgens dit plan`.

| Source alteration | Missed contradiction |
| --- | --- |
| Complete AAPL subset `linked_bots=[]` vs global `[bot8283]` | Bot membership |
| Same subset child `bot_id=999` vs global8283 | Bot identity |
| Same child ID but `name='Other Bot'` | Bot name |
| Same child ID with additional `is_active=False` | Bot state field |
| Same child ID with additional `price_quote_currency='USDT'` | Bot quote field |
| Remove `mode` from both inventory children; add duplicate completed `read_bot_status` for same bot with `automatic` vs original `manual` | Repeated direct status |
| Remove `is_active` from both inventory children; duplicate status False vs True | Repeated direct active state |
| Remove `operational_status` from both inventory children; duplicate status paused vs active | Repeated operational status |
| Remove `dca_day` from both inventory parents; duplicate completed `read_active_setup` same ID with day3 vs original None | Repeated direct setup |
| Remove `base_amount` from both inventory strategy children; duplicate completed linked strategy same ID with amount20 vs original10 | Repeated direct strategy |
| Remove bot `name` from both inventory children; duplicate completed linked bot same ID with `Other Bot` vs original name | Repeated direct bot name |
| Duplicate completed `read_review_history` for same bot/decision ID, action `buy` vs original `hold` | Repeated saved decision |

The existing graph catches several other variants: child `strategy_id`, `is_live` and `mode` contradictions against direct observations; duplicate child IDs; empty/other strategy child list; changed strategy name, amount, currency or execution mode when those fields are supplied in inventory. These controls are not claims of complete source safety.

Structural conclusion: compare all materially supplied fields across **every completed observation of the same typed owner parent, strategy, bot and decision**, with complete inventory child membership checked before narrowing or rendering. A missing legacy field remains unknown, while two conflicting supplied values must block a joined answer. Independent plan/score facts may still be returned under the existing source guards.
