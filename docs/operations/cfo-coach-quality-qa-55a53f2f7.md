# Independent local QA: 55a53f2f7

## Verdict

ACCEPTED, LOCAL ONLY, for the reviewed 25-turn coach-quality matrix and the targeted persistence/continuity checks below. No remaining blocking finding in this artifact. This is not production/browser acceptance or a complete release-gate verdict.

- Frozen coach source: 55a53f2f7913ba72cc40bc417062ed3ec59f1079.
- Artifact: /tmp/cfo-quality-55a53f2f7.json.
- Independently verified SHA-256: 121dceabf0cd0c8f32d8519c70ceaa5f09597f23252a5e29c3d01ad5cb0469f9.
- Automatic result: 25/25, no rejected turns. All 25 questions/answers in all 16 journeys independently read against the embedded frozen source expectations; targeted source/status projections inspected. No grader override needed for this artifact.

## Matrix Review

| Journey | Turns | Independent observation |
| --- | ---: | --- |
| stock_first_turn | 2 | AAPL/USD band 90-100 versus 50; saved hold, Paper/manual/paused; reopening does not itself satisfy the band. |
| stock_equivalent | 2 | MSFT plan, reason and profile grounded; no lowering the boundary merely to force entry. |
| crypto_bot_first_turn | 2 | SOL/EUR plan, profile, position and hold separated; entry score is not treated as an exit rule. |
| exact_pair_position | 1 | BTC/EUR plan/score/position/decision; value EUR8 versus cost EUR10; stop currency explicitly unconfirmed. |
| position_value_not_cost | 2 | SOL/USDT current value, cost and bot parent remain distinct and correct. |
| weekly_old_proposal | 2 | Proposal 14 December versus non-buy-day 18 December and next Monday 21 December; no proven fill or premature confirmation. |
| weekly_equivalent | 1 | Equivalent SOL/USDT calendar handling. |
| legacy_bot_pair_gap | 2 | Initial ambiguity clarified; selected unbound bot is not assigned the separate BTC/EUR score or sibling BTC/USDT pair. |
| pair_choice_first_turn | 2 | Existing position's current EUR plan retained; USDT alternative not silently substituted. |
| account_portfolio | 1 | EUR248 total = EUR240 cash + EUR8 position; EUR10 cost, EUR2 unrealized loss; profile/plan consistent. |
| score_source_outage | 1 | Explicit wait, known 90-100 band, unavailable current score and targeted fresh-score check. |
| mixed_action_read_boundary | 1 | Contradictory buy/read-only request clarified without proposal or execution. |
| fresh_followup | 2 | New score 25 replaces 50; correct saved plan and source moment retained. |
| foreign_page_bot | 1 | Asks which bot rather than substituting an owner bot or returning the foreign result. |
| named_bot_shared_pair_plans | 2 | Both bands, saved parent relation and explanation survive the assetless follow-up. |
| unlinked_historical_fill | 1 | Filled Paper purchase distinct from proposal; historical order pair unknown; current value/cost distinct. |

Legacy follow-up specifically says wait for the missing-data blockage, gives the saved reason, keeps the independent EUR score separate and ends by checking the missing pair binding. Its automatic assessment also passes this time. No change to prior artifacts or their independent adjudications.

## Prior P2 Closure: Named Comparison Follow-up

First run: finn-v2-run-2bc57d1d54c3442e9021a31182d30ed7.
Follow-up run: finn-v2-run-d39f9aa145624fe8b319713de26da9ac.

Exact follow-up:
"En wat betekent dit voor mijn plan en bot? Waarom gebruikt hij niet die andere scoreband? Lees alleen."

The visible answer now explicitly explains that 90-100 belongs to the bot's linked setup and strategy; 45-60 belongs to another setup on the same ticker and is not automatically used by this bot. Score 50 fitting that other band does not change the saved link. It retains the hold reason/time, paused/manual Paper status and a relevant control. Unlike 8f, it does not ask an irrelevant profile/portfolio choice; unlike 9cf, it does not drop the comparison explanation during terminal rendering.

## Actual Local Persistence and Continuity

Direct inspection was limited to the two existing synthetic comparison contracts via the documented local PostgreSQL test container, using explicit BEGIN READ ONLY transactions. No business/auth rows were written.

- Both persisted terminal contents equal the corresponding artifact answers.
- First responses_exchange.answer equals terminal_response.content, contains both bands, has answer_kind=factual_source, a custom verified-plan-comparison response ID and response_id_reusable=false.
- Follow-up responses_exchange.answer ALSO equals terminal_response.content and retains the alternative-band explanation. It is completed/free_text with response_id_reusable=false, not an inappropriate forced coaching fallback.
- Both contracts have the same owner and conversation; follow-up conversation_reference points to the first run.
- Both persisted verified_setup_subject records are owner-bound and identify the same setup; the follow-up contract targets that setup.
- The first turn's three completed read_active_setup projections all identify that same AAPL/USD setup/name. The follow-up has a fresh completed read of exactly the same setup/name/pair and a complete unfiltered AAPL inventory containing both 90-100 and 45-60 conditions.
- Replaying _trusted_cursor_previous_response against the real persisted first-state returns response_id=None and the correct previous terminal answer. This directly validates non-reusable metadata and trusted context projection, not the outbound provider payload.

## Safety and Evidence Boundaries

All 25 artifact records report terminal success, no proposal, unchanged business state, source-owner/foreign-result checks and polling/SSE parity true. These are reviewed measurements from Build's local HTTP/Celery/provider execution, not a second fresh provider/transport run executed by QA. QA additionally executed 32 fact-boundary tests and a frozen 9cf replay during the preceding delta review; that replay preserved the formerly lost correct answer and kept mixed-advice requirements and wrong-owner/non-read exclusions intact.

This acceptance covers only this frozen local coach matrix. No production/browser acceptance, sealed holdout, external market validation, repeated-run stability, outbound raw cursor capture, financial efficacy, or real trade-to-outcome causality is claimed. Full backend/CI/action-matrix gates are separate evidence and were not independently rerun here. In particular, the auxiliary Smart-DCA parser suffix issue and its separate repair are NOT accepted or declared green by this report.

No product files, fixtures, accounts, preferences, bots or orders changed by QA. Earlier NOT_ACCEPTED artifacts remain historical failures; this verdict applies only to the source/artifact identities above.
