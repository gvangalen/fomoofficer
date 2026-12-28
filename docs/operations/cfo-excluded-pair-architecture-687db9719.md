# Architecture review — 687db9719a6f543760da03e48a6eea43669b8f6f

Read-only review of the incremental delta from `1fe5a1143dd54b38616d9aae875a15b9ffab028f` in `/Users/gvangalen/.codex/worktrees/cfo-score-freshness/fomoofficer`. No provider, production, or protected fixture checks. I ran only the pure claim helper against local synthetic evidence.

## Blocker: a factual conditional still waives an unsupported purchase claim

The new `hypothetical` pattern starts with `Als/If` and a position subject, then accepts up to 100 arbitrary characters before the matched purchase. It therefore treats a purchase asserted as the **consequence** of an unrelated factual condition as if that purchase itself were hypothetical. With completed `read_portfolio` evidence, `portfolio_cost_claim_supported` returned `True` for:

- `Als deze positie nu geregistreerd staat, is deze positie voor €10 gekocht.`
- `Als deze positie €8 waard is, is de positie oorspronkelijk voor €10 gekocht.`

Neither current holdings nor cost basis proves either consequent. The exception should apply only when the acquisition proposition itself is inside the hypothetical antecedent, such as `Als je deze positie voor €10 hebt gekocht, ...`. A comma before the purchase that closes an unrelated antecedent should not waive the consequent. Add both cases as negative regressions, retaining the positive genuine-hypothetical tests.

The new colon split closes the reported `Als je het wilt weten:` example without touching numeric time separators, and the previous uncertainty/offset repair remains. The parent's focused run reported 318 passes, but the reproduced conditional counterexamples are a remaining source-authority blocker before release. Earlier NOT_ACCEPTED evidence remains until complete gates and independent live QA.
