# Security source review — f42a4ed0156ced7c6286530a14e0a2625ebd5a2b

Exact-source read-only review of the focused delta from `687db9719a6f543760da03e48a6eea43669b8f6f`, against the earlier [blocker report](/tmp/cfo-excluded-pair-security-687db9719.md). No product edits, provider calls, production requests or protected QA access were performed.

**Result:** no remaining scoped Security blocker for the bounded wording guard. This is not a universal semantic clearance for every possible acquisition paraphrase.

- The helper is now named `portfolio_cost_wording_gap` and returns a bounded reason or `None`; its docstring expressly says `None` is not proof of acquisition. It adds `kostte`, `verworven` and `betaalde` and narrows the conditional exception to a direct acquisition subject with optional amount/auxiliary. An unrelated “if registered/if you mean” antecedent cannot waive a later purchase assertion.
- I ran the pure helper locally with a completed portfolio row. All previously reported contrastive, conditional-aside and Dutch paraphrase counterexamples returned `portfolio_position_acquisition_unverified`; genuine conditional purchases and registered-cost wording returned `None`.
- The minimal-read boundary still invokes the guard on the original answer and both typed recovery paths. A gap leads to existing source-bound recovery or a read-only clarification; it does not authorize or assert a fill. Existing source-time, entity, profile, price and turn-contract checks remain in the path. Separate fill readbacks remain separate facts.
- I inspected the new negative end-to-end cases and positive conditional/control cases. I did not independently run Build's reported 324 focused tests. Earlier failed reports remain relevant development evidence; full backend/provider gates and independent live QA are separate.

Residual limitation: finite wording detection can miss unseen formulations. The helper is acceptable here as one defensive check with an explicit bounded contract, not as evidence that the portfolio cost proves historical acquisition or that all CFO answers are semantically correct.
