# Admin deletion dialog focus correction

PR #1802 merged as `533ec43a9ea386f8d8ff8ec3806f12ccf0363830`. Main CI `51614891817` was cancelled before deployment after a local browser check found a focus defect. The prior successful PR CI and database safety evidence remain historical evidence for that source.

## Reproduction and correction

The actual admin React page was rendered locally against a read-only fake API on ports 19102/19103, with a disposable fictional test address. Sequential typing on the unmodified dialog failed because focus returned to its opening button. The inline close callback changed with every input state update, causing OverlayShell registration cleanup to restore the opener.

The correction stabilizes only the deletion dialog close callback using `useCallback`, shared by OverlayShell and Cancel. It changes no backend, deletion eligibility, acknowledgement, email matching, authentication, or CSRF behavior.

Build browser observations after correction:

- Full email entered sequentially without losing input focus.
- Confirmation stayed disabled before acknowledgement and became enabled after acknowledgement with the exact email entered.
- Cancel closed the dialog and restored focus to the opener.
- No deletion submitted. The local fixture refuses POST/DELETE; no production writes occurred.
- Browser privacy redacts input values, so no direct DOM email-value comparison is claimed. The exact-email gate enabling is observed separately.

The temporary public probe route and fake API are local-only and excluded from the release. Independent focused QA and exact candidate CI are required before the coordinated combined rollout. No production acceptance is asserted by this document.

Independent QA repeated sequential full-email typing, acknowledgement gate, Cancel and opener focus restoration on the actual local admin component: PASS. No POST/DELETE or production action. Existing overlay-utils tests: 2 passed. Backend tree remains `9237e614a6a37d0408df54879f2ea32eb30709cc`. The existing shared busy-state overlay behavior is outside this focused correction; no new shared component change is introduced.

Local canonical frontend typecheck, lint:i18n, test:i18n, test:commands, test:proposals and test:setups passed. audit:high reported zero vulnerabilities. Production build/export and exact-head CI are recorded separately after completion.

Production build/export completed successfully (Next.js 15.5.31), with the temporary probe excluded. Exact-head CI is pending, no rollout acceptance claimed.
