# Independent focused admin deletion dialog QA

Verdict: ACCEPTED_LOCAL for the minimal focus correction on base533ec43a9ea386f8d8ff8ec3806f12ccf0363830. This is not a production/deletion/runtime acceptance.

Source: stable useCallback closeDeleteDialog reused by OverlayShell onClose and Cancel. It removes onClose/requestClose identity changes during email/checkbox re-renders without changing the deletion payload or backend. Tracked delta is3insertions/2deletions in the admin users page. UI git blob f0d5021cd831e1e69ee2209a64841740f2d467fc; backend tree9237e614a6a37d0408df54879f2ea32eb30709cc is unchanged.

Independent local Chrome test (own tab, closed afterwards):
- Initial127.0.0.1:19102 origin failed fixture fetch due to its localhost-only CORS whitelist. Retested the supplied exact http://localhost:19102/public/admin-focus-probe origin successfully.
- Selected Testadressen; opened the fake inactive target's confirmation.
- Used pressSequentially for the full displayed fake email. The input retained focus at delete-user-email through all characters.
- Final submit remained disabled before explicit acknowledgement; checking acknowledgement enabled it. No submit was clicked.
- Cancel closed the dialog and restored focus to the original Definitief verwijderen button.
- Existing overlay-utils tests2/2passed; git diff --check clean. No product files were edited by QA.

Limits: read-only local fixture only, no production account, new login, API business POST/DELETE or protected FINN runner. The existing shared OverlayShell busy-state focus behavior was not exercised; no shared-overlay rewrite is accepted here. The temporary public probe route and node_modules link were untracked test scaffolding and must be absent from the final commit/production export. Final frozenhead/export/CI/deployment verification follows separately.
