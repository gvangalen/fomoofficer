# Security source review — 1fe5a1143dd54b38616d9aae875a15b9ffab028f

Read-only review of the focused delta from `5b26cc270cb5ef124fe1a1b39a57e0f93ecf2602`. **Result: one remaining blocker; this commit is not Security-cleared.** No production, provider or protected QA calls were made.

The original blocker is fixed: the helper now separates `maar`/`but` and resumed position propositions, evaluates multiple acquisition claims, and binds uncertainty to the matched proposition. I ran the pure helper locally with a completed portfolio row; both original contrastive examples now return `False`, while a genuine “cannot confirm for how much this position was bought” returns `True`.

## Remaining blocker: blanket hypothetical opening skips an assertion after a colon

The helper skips an entire clause whenever it starts with `als`/`if`/`suppose`/`hypothetisch`. A conversational opener can therefore hide an explicit acquisition assertion:

```text
Als je het wilt weten: deze positie is voor €10 gekocht.
```

I ran this exact text through `portfolio_cost_claim_supported` with a completed `read_portfolio` row; it returned `True`. The words after the colon assert an unsupported historical purchase. The exemption should apply only when the condition governs the purchase, or the assertion after a colon should be assessed independently. Add NL/EN red regressions and retain the positive genuine-hypothetical cases.

The minimal-read recovery, source/price/entity/profile/turn guards and action boundary are otherwise unchanged in this delta. Build's reported 314 focused passes do not resolve this reproduced bypass. Fresh full gates and independent live QA remain separate acceptance evidence.
