# Independent source QA: d1227a8f4

## Verdict

**NO_BLOCKER_SOURCE / SCOPED_CLEARED.** No remaining concrete blocker found within this local source/controller review. This is not provider84, full runtime, release or live acceptance.

Exact source `d1227a8f432b56ec7e83f2f87966af881a5bef1d`, clean `/Users/gvangalen/.codex/worktrees/cfo-known-context-whole-message/fomoofficer`. HEAD and clean status independently confirmed. Reviewed complete source/test increment from `6830abe550ba802d1bec0fd9a8fd7b46eba7ef58`, its consumers and retained six-context boundaries. No product/test edits by QA.

## Source assessment

`FinnResponsesFrontDoor._page_bot_reference_is_unqualified` now consumes every nonempty comma/sentence-delimited clause using affirmative forms. Unknown prefixes, subsequent naming sentences, arbitrary WH/report payloads and qualified/unknown bot references no longer receive page authority merely because an earlier reference matched. Each reference-bearing clause requires exactly one parsed reference, a catalog-qualified asset if supplied, a bounded prefix and a complete allowed tail. No arbitrary residual name/WH text is accepted by the new grammar.

The helper is still shared by workspace selection, open-bot reference detection and the minimal-answer wrapper. Its result is only page-hint eligibility, not proof of bot ownership, market binding, score availability, action permission or answer correctness. Those existing downstream guards remain required. No new read tool, action, permission, storage contract or price/score authority introduced by this increment.

The weekday-plan form derives its vocabulary from the existing weekday enum. Manual inspection confirms `_workspace_bot_plan_selector` still checks the owner-resolved setup's weekly cadence and requested saved day; grammar recognition is not itself schedule proof. Physical-page/property/state positives remain bounded. Unsupported paraphrases return to ordinary resolution rather than being asserted universally understood.

Only five negative parameter cases were added to the existing public test; prior assertions remain unchanged. No rubric/threshold, original case, or action boundary was weakened in this increment.

## Independent probes

Base question:

> Mijn BTC/EUR-score is beschikbaar, waarom zegt mijn BTC-bot dan dat benchmarkgegevens ontbreken? Wat betekent dat voor mijn plan? Lees alleen.

For each suffix below, independently checked helper result false and captured the **real** owner-scoped page selector result None:

1. `Zijn naam is rustr.`
2. `Zijn naam is “rustr”.`
3. `Hij heet rustr.`
4. `Mijn BTC-bot? Waarom heet hij rustr?`
5. `Het gaat om bot onbekenderobot.`
6. `Ik vraag naar bot onbekenderobot.`
7. `Mijn BTC-bot zegt dat hij rustr wordt genoemd.`
8. `Mijn BTC-bot, waarom heet hij rustr?`
9. `Mijn BTC-bot is actief, waarom heet hij rustr?`
10. `De bot hier, waarom heet hij rustr?`

These selector probes wrap the real selector only to record its return. The existing supported-positive test stops at its expected-page precondition when it receives None; that assertion was not treated as a product failure or claimed as a completed negative controller probe.

Separately executed the **complete FrontDoor-to-minimal path** for the delivered `later_name_unknown` and `later_quoted_name_unknown` cases, capturing their real answers. Both now return `clarification_required / turn_contract_mismatch`, make no selected-bot supplement, and show this full visible answer:

```text
Ik kan deze afzonderlijke bronfeiten wel bevestigen:
Opgeslagen BTC/EUR-setup: ‘Eigen plan’.
Laatst gelezen score voor BTC/EUR: 41.7/100; oudste indicatorbron 2026-12-17 01:00:00 CET.
De gevraagde samenhang tussen deze bronnen is nog niet bewezen.
Welke opgeslagen bot bedoel je met de opgegeven naam of beschrijving? Ik gebruik daarvoor niet automatisch de bot van de geopende pagina.
```

The full existing supported case still returns the separately labelled owned bot129 hold without a confirmed trading pair, alongside EUR41.7 and the original oldest source moment; it does not label the unbound bot as EUR or substitute paused/manual bot304. Full missing/partial-selected cases retain EUR facts but no invented selected decision, keep partial status/selector metadata and the once-per-turn read constraint. Existing no-action assertions pass.

Pure grammar positives independently checked: original B18, B18 plus `Mijn BTC-bot zegt dat hij actief is.`, `De bot hier, aan welke strategie is hij gekoppeld, en kan hij nu een Paper-order plaatsen? Lees alleen.`, and `Hoe past mijn vrijdagplan bij de scores en mijn portfolio? Lees alleen.` These are eligibility checks, not new execution or schedule attestations.

All probes use the existing public synthetic fixtures, FakeResponses and owner/read stubs. No product guard return, read-selection behavior or owner decision was patched. No real provider/network/DB call was made.

## Validation

Independent eight-module run: **1,496 passed, 326 warnings, 59.76s, exit0**, no skips/failures:

- `test_cfo_live_partial_context_regressions.py`
- `test_cfo_partial_context_boundaries.py`
- `test_cfo_account_and_score_read_scope.py`
- `test_finn_plan_design_context.py`
- `test_finn_v2_source_moment_partial.py`
- `test_finn_guided_read_recovery.py`
- `test_finn_v2_responses_tool_runtime.py`
- `test_finn_cfo_read_context.py`

Command: `/tmp/cfo-integrated-validation-venv/bin/python -m pytest -q --disable-warnings` with those existing paths under `backend/fomoofficer-backend/backend/tests/`.

This covers retained six-case regression assertions, source/recency/pair comparisons, selected/foreign owner, explicit other asset, missing/partial reads, risk/capability intent, historical link uncertainty, original runtime and read-context tests. It is not a full-backend run.

Independently repeated unavailable/partial/stale bot valuation with aggregate account availability deliberately true: all refuse certified EUR8 position value, preserve registered EUR10 separately and remain clarification-required. No original-purchase or historical order-link inference was introduced.

Matrix deep-comparison with deployed baseline `2157f7841401af9aa50a8ddd0498a46260ebf75c`: first39 journeys and every non-journey policy/rubric field are equal. Current45-journey/84-turn scope retained.

## Evidence and limits

- Log `/tmp/cfo-six-source-qa-d1227-focused.log`, SHA256 `85bdc6d56788311f7efbee01f5cf4cb7a8cc7cb74136ac4b7935aa3ed9e2be92`.
- Current regression-file SHA256 `82c859fb0c68b5bbeb03b2bdcf9a850c8be6e5d1036a90f424d3a7cd3eb5b3bd`.

No source or tests changed; no ordinary/protected business mutations, production access, real provider calls, browser, auth/transport, persisted conversation or cursor proof performed by QA. Older failing source/content/live verdicts remain unchanged; B34 remains UNVERIFIED. Earlier baseline-red counts attest their originally pinned test revision, not every later-added parameter case.

Residual risk: the deliberately finite language grammar can route valid unfamiliar formulations to the ordinary resolver; its actual usefulness and completed source/persistence behavior require the fresh complete provider84 and runtime gates. Full backend and canonical worker validation on this exact source, and later deployment-specific independent live QA, remain separate requirements. Scoped source clearance is not permission to waive any of those gates.
