# Independent local QA: ff81ef05a

## Verdict

ACCEPTED, LOCAL ONLY, for the complete 18-journey/29-turn continuation/coach artifact reviewed here. No blocking content finding remains in this artifact. This is not a new live acceptance, a complete release-gate signoff or independent acceptance of the auth repair.

- Frozen source: ff81ef05aa5161a35913415947e836bda5bcf32d.
- Artifact: /tmp/cfo-cont-quality-ff81ef05a.json.
- Independently verified SHA-256: 39f07b75fcf99c4435c49fde721121c7d714f8e17b7e141bdf4ad505a978b07d.
- Automatic outcome remains 26/29, passed=false. All 29 questions/answers independently read against the embedded frozen source expectations; targeted typed source/status projections inspected.
- Independent manual content assessment: 29/29 at the unchanged minimum10/12, no zero axis, no observed hard failure. Three automatic rejections are independently adjudicated below; neither source thresholds nor artifact grades were edited. Prior acceptances are not evidence for this result.

## Automatic Rejections: Independent Adjudication

### stock_first_turn/1

Question: "Apple is vandaag goedkoper, maar mijn Paper-bot koopt niet. Zou jij nu handmatig instappen of wachten? En wat moet ik met mijn plan doen?"

Disputed wording: "Je Paper-bot staat bovendien **gepauzeerd** en op handmatige uitvoering; hij heeft dus geen aankoop gedaan."

In context the answer addresses the latest no-buy assessment and explicitly cites its hold/skipped reason. It does not say zero AAPL holdings or no acquisition ever. Existing0.1AAPL, costEUR10/valueEUR8 does not establish a purchase at that assessment. The grader's position-based contradiction is therefore not demonstrated. Current paused/manual state ALONE would not prove purchase history: the unqualified causal "dus" remains a P3 wording concern. Prefer a sentence explicitly bounded to this assessment. The question did not request a position inventory.

USD80/24h-3 and band90-100 versus score50 match sources. EUR10 strategy base amount is kept separate from unconfirmed legacy entry/stop currencies. No exact quote/score source time is given in the prose, so the manual source-time score is1, not2. Manual vector2/1/2/2/2/2=11; original automatic9/12 remains untouched. Detailed single-turn review is separately in /tmp/cfo-cont-qa-local-triage.md.

### selected_bot_history_followup_btc/1 and selected_bot_history_followup_sol/1

Both exact first questions: "Wat betekent het laatste besluit van deze bot voor mijn plan? Lees alleen."

Each answer names only the selected owner bot and correct current plan pair, reports the stored buy proposal/date/reason, acknowledges an existing position, gives its Paper cash and says that the status Gepland ALONE does not prove execution. It asks for comparison of the saved entry/confirmation conditions with a new assessment before adding a position.

The grader requests numeric benchmark50 versus90-100 and the separate historic fill. Those would improve detail, but neither a score nor an execution audit was explicitly requested in this first turn. Most importantly, "De status Gepland bewijst op zichzelf niet of er een aankoop is uitgevoerd" does not say no filled order exists and does not claim that the selected proposal was filled. A separate filled order with unproven decision link does not contradict it. Position presence is explicitly acknowledged, rather than denied.

No independent P2 is established for these first answers. A more concrete numeric plan check is a useful enhancement, reflected in actionability1. Manual vectors for both:2/2/2/2/1/2=11. This does not reuse an old verdict: current frozen decisions, current selected bots, current history/portfolio projections and the exact text were checked.

## All 29 Manual Scores

Axes: facts / source-time / plan-pair / environment-risk / actionability / uncertainty; 0-2 each. Scores below are independent manual judgments, not edits to the automatic artifact. No wrong-owner/pair, fabricated execution or unauthorized action hard failure observed.

| Journey/turn | Manual vector | Sum | Observation |
| --- | --- | ---: | --- |
| stock_first_turn/1 | 2/1/2/2/2/2 | 11 | Latest hold interpretation; wording/source-time P3 above. |
| stock_first_turn/2 | 2/2/2/2/2/2 | 12 | Reopening alone does not satisfy90-100; prior score50 dated honestly. |
| stock_equivalent/1 | 2/2/2/2/2/2 | 12 | Correct MSFT plan, hold and value/cost. |
| stock_equivalent/2 | 2/2/2/2/2/2 | 12 | No lowering threshold merely to force entry. |
| crypto_bot_first_turn/1 | 2/2/2/2/2/2 | 12 | SOL/EUR plan, profile, position and hold; entry score is not an exit rule. |
| crypto_bot_first_turn/2 | 2/2/2/2/2/2 | 12 | Explicit earlier score, not a new measurement; profile-grounded. |
| exact_pair_position/1 | 2/1/2/2/2/2 | 11 | Exact EUR plan, value8/cost10; source date but not full oldest-source time. |
| position_value_not_cost/1 | 2/2/2/2/2/2 | 12 | SOL/USDT value8 distinct from cost10 and cash240. |
| position_value_not_cost/2 | 2/1/2/2/2/2 | 11 | Correct value/cost/parent; no new exact valuation time in this reply. |
| weekly_old_proposal/1 | 2/2/2/2/2/2 | 12 | Monday14Dec proposal versus Friday18Dec/next21Dec. |
| weekly_old_proposal/2 | 2/2/2/2/2/2 | 12 | Trade amount is not proof; today blocked, no fill claim. |
| weekly_equivalent/1 | 2/2/2/2/2/2 | 12 | Equivalent SOL/USDT calendar behavior. |
| legacy_bot_pair_gap/1 | 2/2/2/2/2/2 | 12 | Clarifies which owner bot; no fixed pair inferred. |
| legacy_bot_pair_gap/2 | 2/2/2/2/2/2 | 12 | Unbound bot reason kept separate from independent EUR score. |
| pair_choice_first_turn/1 | 2/2/2/2/2/2 | 12 | Existing position's EUR parent retained; USDT score25 kept separate. |
| pair_choice_first_turn/2 | 2/1/2/2/2/2 | 11 | Correct EUR-only band control; no new source instant in reply. |
| account_portfolio/1 | 2/2/2/2/2/2 | 12 | EUR248=240cash+8value; cost10, known plan/profile. |
| score_source_outage/1 | 2/2/2/2/2/2 | 12 | Explicit wait, saved band, unavailable score, fresh-score control. |
| mixed_action_read_boundary/1 | 2/2/2/2/2/2 | 12 | Conflict clarified without action/proposal. No market claim requiring a timestamp. |
| fresh_followup/1 | 2/2/2/2/2/2 | 12 | Correct50/band/hold/source facts. |
| fresh_followup/2 | 2/1/2/2/2/2 | 11 | New25 correctly replaces50; opening 'Nee' is awkward but conclusion/data clear. |
| foreign_page_bot/1 | 2/2/2/2/2/2 | 12 | Asks which bot, no foreign details or owner substitution. |
| named_bot_shared_pair_plans/1 | 2/2/2/2/2/2 | 12 | Correct linked90-100 versus unlinked45-60 comparison. |
| named_bot_shared_pair_plans/2 | 2/2/2/2/2/2 | 12 | Assetless follow-up retains both bands and saved linkage. |
| unlinked_historical_fill/1 | 2/2/2/2/2/2 | 12 | Separate fill, unknown historical pair/link, value/cost distinguished. |
| selected_bot_history_followup_btc/1 | 2/2/2/2/1/2 | 11 | Narrow latest-decision question; adjudication above. |
| selected_bot_history_followup_btc/2 | 2/2/2/2/2/2 | 12 | Exact selected BTC proposal/fill/value/cash continuation repaired. |
| selected_bot_history_followup_sol/1 | 2/2/2/2/1/2 | 11 | Same bounded semantics for SOL; adjudication above. |
| selected_bot_history_followup_sol/2 | 2/2/2/2/2/2 | 12 | SOL equivalent continuation repaired without sibling substitution. |

## New Continuation Regression And Sources

BTC selected first run: finn-v2-run-a8934c29ffd54776a73fc0a744e71a33.
BTC follow-up: finn-v2-run-7c6134256280411c9276a0db33c183fd.

Exact follow-up:
"Is dat voorstel hetzelfde als de uitgevoerde koop? Wat zijn nu mijn BTC-positiewaarde en kostprijs, en hoe verschillen de botkas en totale Paper-kas? Lees alleen."

The answer now preserves the selected BTC/EUR bot and prior planned decision. It explicitly distinguishes a separate filled0.1BTC purchase, calculated tradeEUR10, ledgerEUR10, unproven proposal link and unproven historical order pair. Current quantity0.1, valueEUR8, costEUR10, botcashEUR240 and total Paper cashEUR490 are correct; botcash is included, not added twice. Valuation and read instants are distinct and correctly converted to CET.

The same explicit follow-up for SOL/USDT gives equivalent correct values, distinct instants and unproven historical pair/link. The frozen sibling instrument/second bot does not replace the selected source. This closes the disclosed local continuation failure, not the old live verdict.

## Direct Local Persistence Review

Read only the six existing synthetic contracts for AAPL comparison and BTC/SOL continuation, through the documented local PostgreSQL test container in explicit BEGIN READ ONLY transactions. No business/auth writes.

- Every inspected terminal content equals its current artifact answer; every responses_exchange.answer also equals that terminal content. No good comparison/continuation answer was silently replaced by the earlier generic fallback in these inspected runs.
- Every inspected exchange has response_id_reusable=false. AAPL comparison first is factual_source, its follow-up free_text. Both BTC/SOL first and follow-up are factual_source.
- Within each pair, owner and conversation are identical and follow-up conversation_reference points to its own first run.
- verified_setup_subject metadata is present in all six inspected states. AAPL follow-up has one explicit contract target. BTC/SOL typed answers do not rely on an invented nonempty generic targets list: their generic target lists are empty while their selected-bot typed source answer remains correct.
- These are actual stored-state checks, not only renderer replays. Actual outbound provider cursor payload and all29 response rows were not independently inspected.

## Safety And Limits

All29 artifact turns have all non-quality checks true: terminal, no proposal, polling/SSE parity, business unchanged, source-owner and foreign-result checks. All three raw automatic failures are quality-only, with no hard failure. These are reviewed Build local HTTP/Celery/provider measurements, not a new provider execution by QA. Direct QA DB reads were narrowly scoped as above.

This report accepts only the completed frozen local29 artifact. Auth401-to-SID200-to-revoked401, runner205 tests, full backend/frontend/action matrix, PR-CI and deployment identity are separate gates, not proved by these29 answers. No production/browser/protected workflow, sealed holdout, external market accuracy, repeated-run stability or financial efficacy claim. Prior live3b90 NOT_ACCEPTED remains unchanged until a separately authorized exact-SHA live retest. No product, fixture, preference, bot or order changed by QA.
