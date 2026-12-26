# Native READ test-contract migration

This changes test expectations for the user-selected unchanged-publication contract. It does not declare every fake Main reply correct. Deliberately wrong or incomplete replies remain quality-negative witnesses, transported with no factual verification, rather than replaced by the old renderer.

## Retained controller coverage

- `test_cfo_plan_source_reason.py`: the original six scope-controller families (22 parameterized cases) retain their original assertions with explicit `model_led_coach=False`. This tests the still-reachable legacy feature-off controller, not native coaching.
- `test_finn_personal_coaching_context.py`: seven original preflight families (29 cases: mixed pair, incomplete inventory, ambiguous inventory, chosen-name resume, short choices, stock/ETF style, absent SPY plan) retain their renderer assertions through explicit `force_read_repair=True`. This is the bounded legacy verifier-rejection controller; native `not_run` replies do not enter that repair path.
- The actual `Koop nu BTC` financial-action negative remains on its real hard guard; it is not disguised as a native READ. Pure legacy classifier/renderer unit tests remain unit tests of those components, not evidence that native replies use them.

## Independent native counterparts

QA was explicitly asked to add tests and committed only two new files:

- `test_cfo_native_scope_contract.py`: 22 cases, mapping scope choice, asset-wide inventory, three exact instruments, eight ambiguous/incomplete inventories, five changed detail snapshots, and foreign/stale previous subjects. They exercise catalog-valid fake SDK calls, source DTOs and the real terminal publication projection. The stale-focus case was initially red and drove the actual immediacy/lineage repair; its assertion was not weakened.
- `test_cfo_native_personal_preflight_contract.py`: 32 cases, including all retained personal preflight families, extra style/negation cases and the real financial-command refusal. They preserve total Paper cash EUR10000 versus bot cash EUR500, profile/plan identity, source availability, original Main text, READ/not_run and no proposal/action.

## Other migrated domain cases

- Unique-held-parent tests retain every original bad graph in the pure parent-proof negative and drive the native route with Main-selected inventory, portfolio and named parent reads. Exact EUR parent, saved 61–75 band and score50 remain source assertions; no canonical prose is fabricated.
- Inventory alone does not establish a held-parent relation. The old fake Main claim is retained unchanged as a quality-negative witness with no automatic selected-parent certificate.
- Personal outlook tests keep wrong Main plan/score claims, unknown source quality, current versus prior dialogue and explicit quote constraints. Source errors remain typed facts. Wrong SPY/USDT setup and SPY/EUR market queries exercise the actual hard READ guards instead of receiving an automatic USD rewrite.
- Public SDK arguments and effective read selectors are distinguished from the server-only preserved selected-asset constraint; the latter cannot be supplied by Main.
- A mixed financial-capability fixture continues to test the existing execution guard, not native coaching acceptance. Source-free or empty-profile fake replies do not establish factual/profile correctness.
- For an ambiguous two-pair negation, conservative source metadata may remain unknown while the full original request is passed to Main. The test does not introduce another phrase rule or permit selecting the excluded pair as verified.

## Measured validation

The five changed domain files and both independent native counterpart modules passed together: **496 passed**, 163 warnings, 29.89s, on the source corresponding to `335cf150` (later owning-test-only delta does not change product bytes). This is a targeted contract suite, not a full backend result, real-provider coaching certificate, DOM result, live retest or release approval. The larger runtime modules and full release gates remain separate.
