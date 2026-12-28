# Live UI private-measurement QA — 2026-12-25

- Target: main/backend/frontend `10240c8cb1ec0f9f7ccbdcb3181db30829354229`.
- Public identity preflight: backend health and frontend build info returned HTTP 200 with the exact target SHA; backend reported production OK.
- Scope: one normal, existing authorized USER session. A fresh frontend tab showed the selected own AAPL 4H Paper bot and linked strategy. A new empty CFO conversation was prepared.
- Consent: clicked exactly once at `2026-12-25T09:10:47.248Z`. The visible diagnostic panel displayed `PRIVÉMETING IS NIET BESCHIKBAAR.` and fixed reason `OWNER_NOT_ELIGIBLE`.
- Result: **BLOCKED / UNTESTED for the three questions**. Questions sent: 0/3. No receipt, SDK trace, encrypted export, answer, feedback, order, bot, plan or settings action was performed. No successful lease was observed, so no lease/SID cleanup is inferred necessary from this attempt.
- First observed barrier: owner eligibility admission. The visible category does not establish which eligibility property failed. It provides no evidence about AI question understanding, source selection, raw answer or publication.
- Prior failed consent attempts remain separate. No account or session switch, retry, fixture change or alternate route followed this measurement.
