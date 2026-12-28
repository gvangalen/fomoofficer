# Targeted independent Analyse indicator presentation QA

Verdict: **SOURCE_BLOCKED P2** pending preservation of mobile unavailable-score reason. Review-only; no product/test changes.

## Finding

**P2 — Mobile removes availability explanation for null-score rows as well as scored prose.** WatchlistScreen.tsx removes row.assessment from the row (around1418) and the detail interpretation card (around1491). `deriveWorkspaceAssessment` at2130 derives that field from interpretation/action, but it no longer has a visible rendering. The workspace row contract (tradamindApi.ts184–201) carries numeric value/score/trend, interpretation/action and freshness, without a separate pending/missing-rule reason field. `deriveWorkspaceDevelopment` at2119 falls back to generic Monitoring when score is null. Consequently a current numeric reading with a missing/pending score whose reason is in interpretation/action loses that reason; it retains value and Monitoring rather than a concise unavailable-score state. This is a source-contract/rendering finding, not a claim that a real production account currently has such a row. The web delta already preserves detail when row.score===null and provides a useful parity boundary. Preserve operational unavailable/pending reason or a concise typed status for null-score rows while removing scored narrative.

## Other checks

- Web `scoreSourceLimit` removal is presentation-only. Two row.detail renderings now gated by null score. Existing buildEvidenceRows normalizes absent/invalid/mismatched evidence to null and constructs pending/stale/missing-rule/source-reading/history explanations, so web operational detail remains; scored generic prose disappears.
- Web grids, values, evidence score math, freshness/source fields, histories/loading/unavailable states, period selection and edit/remove buttons unchanged. No new layout-width/hierarchy mutation besides removed paragraphs.
- Mobile section summary/standard interpretation/monitor narrative removed; indicator label/value/development, source timestamp/stale marker, history chart/period control/loading availability and hide/CFO buttons remain. Exact-pair section's explanatory Text removal does not remove its per-indicator history period controls. Unknown value renderer and section score dash unchanged; no fictitious zero introduced.
- Deleted helper functions generated generic static interpretations and had no other callers. API/resource/controller/model/coach/actions untouched; only two presentation files differ from baseline.
- `git diff --check` passes. No new tests needed for these render/copy changes; Build-owned typecheck/build checks are not claimed as independently run here.

## Exact reviewed delta

Baseline109fe3ea723c61b171c636f4c2173a1d86bcc958; dirty diff SHA256 `226831f0f326bec92533915ed09347b303dbcfbc91b1f58507e575c305389d8a`.

- `frontend/fomoofficer-web/components/workspaces/asset/AssetWorkspaceV3.jsx` SHA256 `2375b337ec3a57cb34a9a0bfe269d168220dc12eeeaf39a033f3b79f6a84f899`
- `mobile/src/screens/WatchlistScreen.tsx` SHA256 `dbc30cdada5479fe507daa4e0b18c91724b4e920eea8cf3139612502f4581fad`

No GUI/account/production/auth/main action performed. This delta is not installed build8 or live acceptance; small-screen alignment and actual native/web rendering remain untested. Root diagnostic release slot untouched.
