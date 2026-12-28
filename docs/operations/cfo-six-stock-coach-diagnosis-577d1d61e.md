# Stock coach first-turn diagnosis — 577d1d61e

## Scope

Read-only inspection of the public synthetic local `stock_saved_reason_followup/0` turn in `/tmp/cfo-six-provider-full84-577d1d61e.json` and source at clean `577d1d61e`. The full 84-turn run and independent QA were still in progress. No production/protected data, source edits, provider calls or release verdict.

## Observed source facts

The delivered turn is `clarification_required`. Its text names the saved parent setup, strategy, held Paper bot, hold reason, current 50/100 score, saved 90–100 band and €8 current value/€10 registered cost, but then says their relationship is unproved and asks which plan belongs to that bot. That last question is the failed actionability step.

The completed reads in this same turn consistently identify setup 16454, strategy 12050 and bot 7953. The global unfiltered inventory is complete with that one setup and matching linked children; narrower complete inventory projections agree. The Paper portfolio row has positive AAPL holding and the same three IDs. All score reads select AAPL/USD at 50; the current saved band is 90–100. The bot status gives `hold`, the saved reason, `planned` and paused/manual Paper status. These reads prove the current parent and the current score-band mismatch. They do **not** prove a fill, historical order pair or executable future price.

As a source-only diagnostic, the existing `render_coach_source_fallback` produced a concrete wait/plan answer from these actual local reads with topics setup/score/bot/portfolio, and `coach_source_coverage_gap` returned `None`. That establishes the required renderer exists. It does not establish that the exact persisted turn contract or every later verifier would accept that candidate.

## Structural cause and minimal repair direction

`_minimal_read_answer`'s outer partial wrapper (`finn_v2_run_service.py` around 2200–2279) gathers individually verified `known_read_facts` for rejected reads. It then **always** appends “De gevraagde samenhang ... is nog niet bewezen” and, absent a narrow subject branch, “welk opgeslagen plan ... hoort” before returning `clarification_required`. There is no positive owner-parent proof at that decision point, so a safe rejection upstream becomes a false statement about a relationship the same trace already establishes. This is a genuine shared recovery gap, not an appropriate unresolved-parent answer for this trace. The exact upstream rejection reason and turn contract are not present in the public artifact, so this report does not assign that earlier rejection a proven cause.

Before the generic partial wrapper speaks about missing relationships, attempt the existing source-bound coach recovery using one affirmative current-parent certificate: complete coherent inventory, exact setup→strategy→bot IDs, matching Paper position, exact pair/market score, current bot decision and required profile/portfolio reads. Preserve all existing coverage, clock, entity, price, amount/currency and turn-contract checks. If the certificate or a required fact fails, keep `clarification_required` and ask only about the **specific** missing source. Separate current setup/bot linkage from unproved historical fill/order linkage. Do not select by page, last read, stock alias alone or a model default. The closed-market/handmatige-instappen intent may need the established market-session boundary, but a word-specific patch is not evidence that the parent is unknown.

## Useful regression

Use the same question with the exact current graph and one score below its stored band: require a source-bound next step, saved reason and no parent-choice question; require no implied filled order or historical pair. Repeat with conflicting inventory child, sibling setup/quote, duplicate positive bot, missing score or missing decision to confirm the controller asks a source-specific question instead of borrowing another plan.

## Addendum: exact runtime contract and rejection

The later public synthetic runtime export `/tmp/cfo-six-stock-coach-runtime-public.json` contains the persisted exchange and turn contract. The initial model draft already gave a directional wait answer, but the minimal controller rejected it with `score_condition_predicate_unverified`; this safety rejection is appropriate to keep. The contract has exactly one target (setup 16454), `focused_setup_id`/strategy lineage, `personal_plan_advice=True`, topics `setup/bot/score`, and all required source states completed. `ordinary_coach_recovery_subject(...)` returned `None`, so the existing typed coach renderer was not tried before the generic partial wrapper.

The failing gate is the whole-request grammar `_ordinary_current_request_consumed` in `finn_v2_coach_evidence_plan.py` (around 1568). A local pure check on the exact question returned `False`: the first clause begins “Apple is vandaag goedkoper, maar mijn Paper-bot 7953 koopt niet”, followed by “Zou jij nu handmatig instappen of wachten?” and “En wat moet ik met mijn plan doen?”. These composite clauses are outside its bounded forms. This explains the missing typed recovery without attributing source authority to the page or a hidden selector.

The minimal repair should preserve the whole-request entity safety boundary but allow this **single proven current decision** through a positive source certificate: exactly one contract target, explicit bot ID bound by complete coherent owner inventory and fresh linked setup/strategy/bot/portfolio reads, exact catalog asset/quote and score, no other named or numbered subject, read/evaluate intent, no execution request. Then call the existing typed coach renderer and all postchecks. The original model draft stays rejected. Questions with extra unresolved subjects or conflicting parent rows still fall back to source-specific clarification. The current generic wrapper must not state that the current parent link is unknown when that certificate succeeds.
