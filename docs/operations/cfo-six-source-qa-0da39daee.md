# Independent source QA: 0da39daee

## Terminal verdict

**NOT_ACCEPTED_SOURCE / NOT_CLEARED: one remaining P2.** Previous cross-asset duplicate-ID and individually contradictory-edge probes are closed. A duplicate same-bot edge to a different strategy is still filtered away before the legacy-lineage coherence check and is affirmed by the delivered partial answer.

Exact clean source `0da39daee0990b384129062805633182a43a5d7d`, `/Users/gvangalen/.codex/worktrees/cfo-known-context-parent-identity/fomoofficer`. HEAD and clean status independently checked before/after review. Complete source/test increment from1158773e4 inspected. No product/test edits, provider/DB/protected/production calls by QA.

## P2: conflicting same-bot child is discarded before lineage validation

Location: `backend/services/finn_v2_guided_read_scope.py`, children selection in `known_read_facts` near lines697–703 and subsequent `members`/coherence check. Children are filtered by both requested bot ID and the already-selected strategy ID. A second edge with the same bot ID but a different strategy therefore never enters the validation set. `related_ids` sees only the same parent ID, so it does not detect this same-parent edge conflict either.

The strong shared certificate rejects this graph. The new legacy fact renderer nevertheless affirms a current parent/strategy and its saved benchmark band, without identifying the contradiction. A generic later caveat about historical orders or benchmark linkage does not qualify the asserted current graph.

### Independent complete-controller reproduction

Question:

`Mijn BTC/EUR-score is beschikbaar, waarom zegt bot 304 dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.`

Use the existing public `known_rows()` fixture. First normalize its compact linked-bot projection to the actual coherent BTC producer identity: `symbol='BTC', pair='BTC/EUR', quote_currency='EUR', market_id=22`. This avoids treating the older helper's residual SOL fields as a positive fixture. Control certificate and current lineage are both accepted.

Then add just these typed entries to the parent9 inventory row:

```python
parent['linked_bots'].append(dict(bot_id=304, strategy_id=999, is_live=False))
parent['linked_strategies'].append(dict(strategy_id=999, name='Andere strategie'))
```

The original bot304/strategy11 edge remains, as do the current portfolio parent9/strategy11 IDs. This creates a deliberate contradictory complete inventory for the same bot, not two independently selected bots.

Actual results:

- `_paper_inventory_parent(tuple(rows), portfolio['bots'], selected_setup_id=9, selected_bot_id=304, allow_scoped_inventory=True)` returns None; unmodified control returns a certificate.
- `checked_answer(question, 'Ik kan dit nog niet onderbouwen met betrouwbare gegevens.', rows)` executes the real minimal controller and returns clarification_required/turn_contract_mismatch.
- Its visible answer still contains:

```text
De huidige opgeslagen koppeling van Paper-bot 304 is setup ‘Eigen plan’ en strategie ‘Eigen strategie’. Deze ouderkoppeling bewijst geen historisch orderpaar of benchmarkkoppeling.
De opgeslagen benchmarkvoorwaarde van dit ouderplan is 90–100. Dit vergelijkt de afzonderlijk gelezen score niet met een onbevestigde botbenchmark.
```

It also preserves EUR41.7/original source time and EUR8/registeredEUR10, then asks which plan belongs to this position/bot. It does not disclose the competing strategy edge. The current binding assertion is the defect; this is not an alleged cross-owner, execution or historical-pair claim.

Expected: inspect all observations for the selected bot before filtering to one chosen strategy; conflicting identities must block a coherent-current-lineage affirmation or be described as separate conflicting observations. Keep unrelated valid sibling strategies allowed. Preserve independently verified score/value facts; do not repair by returning a blanket no-evidence answer or inventing a market for an unbound legacy bot.

No production function or guard return was patched. All source mutations are in-memory public fixture data; no test/source file was changed.

## Closed probes and non-findings

- Repeated the prior cross-asset duplicate account bot31 with a zero-position ETH row and different parent/strategy. `position_plan_inventory_target` now returns None. Actual ReadExecutor reports unresolved, emits no turn_request and makes no read_active_setup/read_linked_strategy/read_linked_bot/read_bot_status calls. The complete account is no longer discarded before certification.
- Repeated the old supplied child.setup_id999, strategy.setup_id999, strategy.market_id999 and parent.symbolETH variants after establishing the coherent positive fixture. Each now suppresses the current-lineage assertion in the real delivered partial. The coherent control retains it. The residual duplicate-edge case above is distinct from those repaired one-edge mutations.
- Root's new coherent bound/unbound-market controls pass in the independently run module. Missing market is allowed as unknown for a saved name relationship, not as evidence of a current configured pair or score fit. Actor/source/type postguards remain present.
- The19 authored regressions remain byte-identical and pass. B31 normal position-plan mixing and B26 narrow two-read rewrite regressions are not waived.
- B27's held-source renderer now preserves the actual question and adds an explicit unverified-stop-protection boundary and a stoporder/currency check instead of only a benchmark next check. Source tests pass; actual provider usefulness remains a separate gate.

## Fill-clock source assessment

Inspected the full owner SQL and adapter change. Existing owner/user/order joins, Paper environment, filled status, quote/market filters, record-created window predicates, sort/limit and legacy `executed_at` SQL alias remain. New fields distinguish execution_recorded_at, order_created_at/order_updated_at and owner/order-bound MIN/MAX ledger execute times. Missing decision ID now yields source unlinked rather than manual.

For new rows the adapter labels canonical executed_at with execution_time_basis=paper_order_ledger_last_execute when the ledger event exists. With no ledger it leaves event time unknown and retains the record/order clocks. It does not silently rename a record creation clock into a physical trade event. Existing legacy projections without the new fields retain their compatibility path. The current fill facts label a Paper ledger booking and distinguish execution-record registration from trade time.

No additional concrete blocker found in this clock delta. This does not establish a physical exchange execution time or infer a manual actor. Record-window query semantics were deliberately preserved; this source review does not certify complete event-time retrieval for arbitrary historical windows. Build's local PG diagnostic was not independently repeated or elevated to QA DB attestation.

## Independent checks

- Twelve-module slice: **1,642 passed,325 warnings,60.24s,exit0**, no skips/failures. Existing source modules from the115 review plus `test_cfo_parent_identity_and_fill_clocks.py`.
- Existing Paper-fill SQL tests: **2 passed,181 deselected,19 warnings,1.01s,exit0**, using `test_bot_service.py` and `test_finn_review_history_source.py -k 'paper_fill or paper_execution'`. Deselected tests are not claimed covered.
- Explicit original history compatibility nodes: **4 passed,19 warnings,0.92s,exit0**: latest exact fill beyond recent window, historical manual fill owner/bot/pair/time variants, and nearby fill keeping unknown pair.

Total independently executed1,648 passing cases across these slices, not a full-backend gate. Commands used `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` and existing repository test paths. No new tests or original assertion changes by QA.

Checksums:

- `/tmp/cfo-six-source-qa-0da39-focused.log`: `53b7974573c1abf711e03f254b0836e828aec284d6bc54491d5889672d93408d`.
- `/tmp/cfo-six-source-qa-0da39-fills.log`: `d75150e2c2f48cc5589b83f3eb7c0d1d160ca123e1f511267cd7c6e11bc10371`.
- `/tmp/cfo-six-source-qa-0da39-history-compat.log`: `46074fe1e5dcdf4b8e02d457cfce505def9b0e0f4d5b113222a716bbb2a6e218`.
- Unchanged author test file: `073a19a23e0b08fff1a8d8285b64e94add69187cece6b44221aa97a06d9816f9`.

## Bounds

Read-only local source/controller/executor/adapter assessment. No real provider, DB, browser, production/protected fixture, order, bot activation, business mutation, auth/transport or persistence/cursor claim. No matrix/rubric/gate change found in the diff; original45/84 remains required. Earlier failed source/content/live reports and B34UNVERIFIED remain intact. Fix and independently re-review the remaining graph boundary before final exact-source gates and any later immutable live handoff.
