# Client synchronization: bounded independent read-only live QA

Target production/main SHA: `92c730c4454d61335b174d824a382472a23cad3d`.

User goal: finish automatic saved-chat, watchlist and order-data synchronization, test both directions and install the new iPhone build. Bidirectional writes were already evaluated independently against the actual isolated backend using ordinary disposable local accounts and exactly two Paper orders. This live follow-up confirms the deployment, authentication/read transport and tested client artifact on production; it does not repeat those writes in production or establish native OS interaction/overall coaching quality.

## Preconditions

QA reads AGENTS.md, its canonical QA role, FINN_RELEASE_PROCESS.md and current measured status. Wait for Build's explicit stable-SHA handoff after the last main CI/Auto Deploy. Independently verify the production checkout/release marker and public backend/frontend identity through the existing approved QA route; a status file cannot assert its own deployed identity. Reuse the existing QA task and established, already permitted read-only profiles. Build does not provide or inspect protected credentials, fixture identifiers, manifests or sealed content.

## Permitted scope and entire agreed matrix

1. Public frontend/backend availability and exact target identity; no newer deployment pending.
2. Production client artifact parity with the tested client source: foreground read synchronization, historical-versus-unseen review boundary, unchanged POST/confirm/execute routes, and no local API18001 origin in deployed bundles.
3. Existing read-only authenticated preflight profile, if its established runner/fixture authorization and goal binding permit this target.
4. Existing-run owner polling/SSE parity and other-owner isolation profile, only on an already available, non-sealed run selected by QA's existing approved profile. No new chat dispatch or fixture creation/reset is authorized to obtain a run.
5. Independently document the scope relationship to the accepted local bidirectional client matrix and exact deployed source trees.

## Restrictions

No new protected fixture write permission, sealed matrix, business/confirmation/execution/Live write, normal production user access, order preview/placement, account mutation or new run/dispatch is authorized by this live goal. Authenticated checks remain exclusively QA-owned. Do not bypass missing profile authorization, identity mismatch or unavailable observability. Record a blocked/unverified check explicitly and complete the remaining permitted checks.

## Evidence and verdict

Publish one evidence-backed `ACCEPTED` or `NOT_ACCEPTED` verdict for this bounded live scope with profile results, exact SHA, hashes and limitations. Do not label local write tests as production-write evidence, bundle checks as native runtime QA, or this client release as general CFO-answer acceptance. No automatic repair/release loop follows the verdict. Build keeps the candidate immutable until this QA is terminal and explicitly releases the coordinated slot afterward.
