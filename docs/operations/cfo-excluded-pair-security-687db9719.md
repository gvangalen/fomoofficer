# Security source review — 687db9719a6f543760da03e48a6eea43669b8f6f

Read-only review of the focused delta from `1fe5a1143dd54b38616d9aae875a15b9ffab028f`. **Result: the two reported conditional bypasses are fixed, but source-authority coverage still has a blocker.** No production, provider or protected QA calls were made.

The helper now checks each acquisition claim, splits a nonnumeric colon, and grants the hypothetical exemption only when the condition governs the position acquisition. I ran its pure function with a completed portfolio row: the NL/EN conversational “if you want to know” claims and earlier contrastive claims now return `False`; genuine conditional purchase and explicit uncertainty return `True`.

## Remaining blocker: ordinary acquisition paraphrases still pass

The guard promises to reject inferred historical acquisition from current holdings/cost, yet these unequivocal Dutch assertions each returned `True` with only a completed `read_portfolio` row:

```text
De positie kostte bij aanschaf €10.
De positie is destijds voor €10 verworven.
Je betaalde bij de aankoop van deze positie €10.
```

The control “Deze positie heeft een geregistreerde kostprijs van €10” also returned `True`, as it should. The three assertions above lack purchase verbs covered by the current regex or use a different acquisition sentence shape. Since the new helper is invoked as a universal minimal-read source-authority boundary, these are material false acceptances. Add red end-to-end tests, then cover the acquisition proposition without treating registered cost or separately verified fills as the same fact. If the intended guarantee is narrower, document that scope and do not claim a universal cost/acquisition boundary.

I attempted a direct `_minimal_read_answer` probe with the system Python, but its Pydantic 1 installation cannot import the backend's Pydantic 2 schema (`constr(pattern=...)`). I therefore claim only the pure helper result, source inspection and inspected tests; I did not independently run Build's reported 318 focused passes. Full backend/provider and independent live QA remain separate.
