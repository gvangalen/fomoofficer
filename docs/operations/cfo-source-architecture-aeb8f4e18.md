# Architecture review — aeb8f4e185e9848280d24a6f66c40cdca3e2ca2e

## Scope

Read-only diff against `b1aecc619332cf4c830b8c4d30fdd0d7471fb4f7` in the clean `cfo-factual-catalog-subject` worktree. Inspected `finn_v2_source_moment_partial.py`, `asset_catalog_service.py`, `finn_v2_responses_tool_relevance.py`, and the changed tests. I did not run provider, runtime, database, or production checks. The reported 2,775-test result is Build's evidence, not an independent measurement here.

## Findings

**Scoped architecture clearance; no blocking boundary defect in this delta.** The factual-score change is syntax normalization in the existing `_factual_score_projection_text` / `_covered_factual_score_fields` path. It neither selects a market nor manufactures a score. `factual_score_read_pairs` still demands a completed exact score identity, checks positive and excluded pairs, and for a pairless question requires a coherent `read_active_asset` identity and exactly one matching score observation. Multiple named assets and an excluded-only pair remain unresolved. The new coordinated “met hun oudste bron” tail is still inside a whole-request match; it adds the oldest-source field but does not parse a score *of* the oldest indicator as an independent benchmark.

The Smart DCA change is confined to the provider relevance instructions for an already selected proposal action. It distinguishes “make a proposal, buy nothing” from refusing the proposal itself, while preserving `tool_choice="none"`, `store=False`, the boolean provider decision, and the later action-contract/confirmation checks. It does not grant execution or choose a new operation. The new test deliberately verifies that both provider boolean results are passed through; provider alignment in natural language still requires the separate action/provider gate.

## Scope limit

This syntax normalizer replaces catalog **ticker symbols** in a question, not display names or aliases. For example, the catalog recognizes “Bitcoin” as BTC and “Apple” as AAPL, but `_factual_score_projection_text` substitutes only `BTC`/`AAPL` tokens. Those natural-name phrasings therefore need the existing broader route and are not established by this fix. This is a coverage limit, not a new identity bypass; do not describe the delta as support for every catalog alias. A future extension should normalize the exact catalog mention span and retain the current `factual_score_read_pairs` proof.

## Follow-up outside Architecture source clearance

QA should validate the bare-ticker and coordinated-source questions end to end; the action gate should verify the two proposal/no-buy wordings and a true refusal/hypothetical. Current Build backend/provider gates were still in progress at review time. This source review is not release acceptance.
