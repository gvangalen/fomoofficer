# Mijn Plan — setups with linked strategies

Application source: `7cc567b1b08872e5e945173de031703c599db06b` on draft PR #1791; base main `f5f3bfa73d817a757cbe84a5e07fb313f43026ff`. Earlier Analyse single-card/footer changes remain included.

## Resulting behavior

Mijn Plan uses one existing plans list. Each setup shows its own name and every linked strategy, with separate direct setup/strategy edit actions. A separate plus action adds a strategy with its parent setup locked. There are no separate setup/strategy tabs or management link. The existing hidden Strategy route remains compatible.

One owner-scoped mobile strategy query supplies the grouped rows, replacing per-setup request fan-out. Setup identity/deduplication uses IDs. Opening an existing strategy re-reads the exact selected owned ID and validates its parent; missing/malformed/moved IDs or failed reads cannot become creation. The editor initializes from the full owned record and retains stale-save and mounted-scope checks. Blocked delete errors are visible in the shared confirmation dialog, with a single-flight lock. An active summary with no strategy ID opens only read-only details. Modal close is blocked during saves; each new modal session resets the busy state so reopening after a save cannot retain a stale close lock. Saves refresh the grouped plan resources.

Plan deletion now re-reads current owner-scoped links before its existing delete flow and blocks unreadable, malformed, changed or multiple links before the first delete. The existing two-request single-strategy delete flow remains non-atomic; a concurrent later link or failed second request can leave the first deletion committed. Atomic all-or-nothing deletion would require a separate backend change and is not claimed here.

## Build and independent source validation

- TypeScript passes; Expo lint has 0 errors and 80 existing warnings.
- Existing mobile suite: 111 passed, 0 failed.
- Web, iOS and Android Expo exports pass; these do not prove native runtime acceptance.
- Signed iOS Release build succeeds with strict codesign verification.
- Native JS bundle SHA256: `0af98a53b772dc0ba88f744615d285b21ccafb7deb7b373ce550b4afc3624173`.
- Independent Architecture: grouped multiple-strategy handling and bounded bulk query close both reported blockers.
- Independent Security: explicit edit/create mode, ID validation, parent checks and fresh delete preflight close reported scoped blockers. The non-atomic backend boundary remains recorded above.
- Build diagnostic component harness `/tmp/my-plan-linked-editor-check.cjs`: 12 cases pass, covering invalid/missing IDs, wrong-parent/failed lookup, choosing the second linked strategy and explicit locked-parent creation. Actual component code is transpiled with mocked reads, not a production or independent runtime test. Harness SHA256 `fb420da76e032c8e4865257a99b31bfa09b3618411d035cf0afd8d821a87b8d5`.
- Existing temporary editor race harness `/tmp/my-plan-editor-race.cjs` rerun on this source: four cases pass (setup/strategy deferred reads cancel on unmount; mounted double taps yield one save). Build diagnostic evidence only.

## Independent local runtime QA

Independent QA: **ACCEPTED for the requested isolated local integration**, terminal on `7cc567b1b`.

- 320/390px: one plans list, no tabs or horizontal overflow. Both strategies under a setup show their names and open the correct populated ID-specific editors; the setup row opens its editor.
- Real backend: explicit creation locks the parent, POST200; cancel preserves the stored amount, PUT200 updates the correct row and reload shows it. Failed lookup offers retry without creation. A synthetic wrong-parent response opens no form and sends no PUT.
- Final multi-strategy delete repro: visible refusal alert, owner readback retains both temporary strategies and setup (zero deletes). After save, a subsequent editor with a forced lookup failure can be closed: busy state resets.
- Linked-row/editor checks on `04f71094a`/`6e8ed6b20` are retained; final `7cc567b1b` specifically retested confirmation/error and busy-state fixes. Temporary strategies and disposable setup2 were cleaned up with owner guards, without bots/orders/production fixtures.
- Screenshots: `/tmp/mobileqa-linked-rows-320.png` SHA256 `6f3e5970908c3a311e170d03e860040d76391f5aaff41c158ba1c59859c77bc4`; `/tmp/mobileqa-linked-rows-390.png` SHA256 `9e21a42d695e6ac170e6733fea0380077343a6521b8e719725c8708c78ad9c92`.
- Physical native Mijn Plan screens were not independently observed.

 Duplicate-setup-name fixture creation was rejected by the ordinary API with HTTP409, so ID-based deduplication is source-reviewed rather than claimed as a successful duplicate-name runtime case.

Interactive CRUD uses disposable accounts and the isolated API18001/PG55434/Redis56381, with no bot activation, order execution or protected production fixture. Native installation/launch and native screen acceptance are separate from web testing. The native app uses its existing production API configuration; automatic loading calls are not audited by an installation check.

No main merge or production deployment is part of this followup.

The newest signed native artifact is ready, but installation has not been completed because the connected phone was locked. An unlock request is pending.
