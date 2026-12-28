# Read-only Security and structural review: b5357051b53d1e6434605b3d7fe43715fcaa65e9

Verdict: **NOT CLEARED**. The previously measured quoted-name, explicit-ID and Paper/Live-bot variants are blocked, but unquoted invented claim subjects can still borrow the current AAPL strategy's USD amount. This is source review only, not provider, CI, deployment or live QA acceptance.

## Baseline and checks

I reviewed clean pinned `/Users/gvangalen/.codex/worktrees/cfo-provider100-claim-actor-proof/fomoofficer` against frozen eb56, including the claim-side ID/name/mode checks, their `_minimal_read_answer` integration and the trusted internal readback path. I ran two relevant public test modules in the compatible local venv: **44 passed**. I used the public AAPL stock fixture for an independent in-memory finalizer probe. The author reports 2,299 CFO and 1,229 existing runtime tests; I did not repeat those suites. No product files, database, HTTP, provider, protected fixtures or production state were changed or accessed.

## P2 blocker: unquoted invented plan/bot name can still receive USD amount

The new `_usd_strategy_base_claim_supported` now scans both question and answer clause for explicit numeric IDs, quoted setup/strategy names and `Paper-bot`/`Live-bot` modes. Its unquoted-name check, however, only recognizes **known source names** that already appear in the text. An unknown unquoted noun phrase is not compared with the certified setup → strategy → bot tuple.

Public finalizer reproduction: with `cfo_stock_current_decision_read_context.json`, set the completed owner AAPL strategy and its inventory child currency to USD, retaining `base_amount=10`. Ask `Wat is het opgeslagen basisbedrag van mijn AAPL-strategie? Lees alleen.` Each of these model drafts returns **completed, unchanged** from `_minimal_read_answer`:

- `De basisinleg van mijn Andere AAPL-strategie is $10.`
- `De basisinleg van het Groei-plan is $10.`
- `De basisinleg van mijn bot Rustr is $10.`
- `De basisinleg van het Live-plan is $10.`

The only attested USD basis is for the current AAPL strategy; no source proves those named subjects. The first is same-asset sibling confusion; the latter three introduce different plan/bot/mode labels. For this narrow USD basis claim, consume the subject phrase as an exact certified source name/ID/known generic reference before granting the amount. An unconsumed unquoted label must not inherit the one matched strategy's amount. This need not become a universal natural-language parser, but it must close the supported claim form at this branch. Existing owner graph, source/time/entity/profile/turn checks and the model-to-typed recovery boundary remain mandatory.

## Scoped positives

The eb56 measured drafts naming `Ander AAPL plan` in quotes, strategy/setup #999, bot999 and `Live-bot 7953` now reject; a correct AAPL/Paper-bot USD basis and the internally rendered assetless strategy readback remain positive in public tests. EUR8 portfolio valuation and separate USD80 AAPL quote retain distinct roles, and the previous risk/two-bot/current-parent deltas were not changed in this pin. The measured unquoted-name bypass prevents source clearance.
