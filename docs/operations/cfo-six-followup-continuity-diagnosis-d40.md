# Read-only diagnosis: `je opgeslagen setup` after held-position answer

Source: clean d40 application tree; local synthetic provider artifacts `/tmp/cfo-six-provider-full84-d40a0ed03.json` and `/tmp/cfo-six-provider-full84-9b7c2f81f.json`. No production or protected data read. This is a source diagnosis, not an independent QA verdict.

## Observation

Both runs answer turn 2 with the same two-choice pattern: `Voor BTC/EUR heb je 2 opgeslagen setups ... Welke setup wil je bespreken?` The 9b judge marked that turn passed; the d40 judge marked it failed because turn 1 had already proved the held position's bot-linked setup. The product behavior did not visibly regress between these two artifacts. The different judgments expose a pre-existing continuity gap.

D40 turn 1 `evaluate_plan` has `position_plan_resolution.status=resolved_current_parent`, setup 21973, bot 10271, strategy 15922, BTC/EUR; its `turn_request` focuses setup 21973. The answer names that exact setup and bot. Locally replaying existing pure `resolve_current_plan_sources` + `verified_plan_source_subject` on its recorded trace returns a unique held-position certificate for setup 21973. Existing `verified_selected_setup(previous)` returns `(21973, name)`. Turn 2 has `conversation_reference_kind=previous_verified_response` and a completed `get_saved_setup_inventory` for BTC/EUR with setups 21973 and 21974.

## Source seam

`FinnResponsesFrontDoor.run` calls `continued_setup_pair` first (around lines 3317–3412) for the short phrase `je opgeslagen setup`. That helper intentionally returns only an instrument, BTC/EUR. The early branch then reads current pair inventory. It re-reads a selected setup only when `setup_count == 1`; with two rows it returns `saved_setup_collection` immediately. The later `verified_selected_setup(previous_response)` path (around line 6601) is never reached. The collection verifier (answer_verifier around lines 4562–4627) lists both rows and asks which, without considering a prior verified selected subject.

## Bounded correction for Build consideration

Within that existing early continued-pair branch, first derive `verified_selected_setup(previous)` from the immediate owner/conversation-bound completed prior turn. If it yields a subject, require the fresh complete coherent pair inventory to contain exactly that setup ID with matching name/instrument/market and no contradictory observations. Re-read that exact ID with the existing `get_active_plan_and_strategy` path and use the existing selected-setup renderer/guards. A second same-pair setup should remain visible as an alternative, but should not erase the proven held-position referent. If the certificate is absent, stale, not current, mismatched, or inventory conflicts, retain the current two-choice response. No prior prose, page default, or model selection should serve as authority.

## Tests that matter

- Immediate owner-verified held-position answer, then `je opgeslagen setup`, with two same-pair setups: selects the held bot's setup after fresh ID read.
- Same follow-up after unrelated/foreign/stale or unverified prior turn: keeps the inventory choice.
- Fresh inventory lacks or contradicts prior ID/name/pair/market: no selected answer.
- Genuine request for both setups or a newly named other setup: retain explicit user scope.

Limits: The artifact does not expose the persisted `verified_setup_subject` field directly. The pure source replay shows the first turn has enough evidence to mint it, and the loader marks the previous turn verified and immediate; a controller regression should confirm the persisted handoff before implementation is accepted.
