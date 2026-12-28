# PR1802 — authorized admin cleanup release goal

The active user request is final checks, merge and deploy PR1802. Product source is1f2c36a7fa51894af3635cd8d7fdd7fff9362e1e, based on main/publicffc03083af0855f0cad380b7e43e72b7c689aff3. All12 independently reviewed product-source hashes remain unchanged. The final candidate adds the required generated web export and measured release documentation only; immutable candidate and live SHAs will be supplied directly rather than claimed self-referentially.

## Required scope

Build requires all five exact-head/main CI jobs, latest successful AutoDeploy, and public backend/frontend HTTP200 with the exact deployed main SHA. The previously red CI51607674507 is retained: frontend-quality rejected the missing tracked export, while backend10066passed/38skipped, Security, workflow and mobile passed. No test threshold or workflow is relaxed. Of38 CI skips,25 are this feature's explicit opt-in PostgreSQL cases; those ran successfully on isolated local PostgreSQL under Build, independent QA and Security.

Independent QA reviews final product-source parity, generated admin export/links/DELETE confirmation wiring and retained source/local test evidence before merge. After successful deployment, reuse that QA task for one bounded terminal release verdict: exact remote main/CI/last AutoDeploy/publicidentity, public admin static export presence and consistency, and no new deployment pending. QA owns any authenticated runtime verdict. Build does not invoke protected FINN profiles or inspect protected fixture material.

## Limits

This rollout deploys a capability; it never deletes or changes existing production accounts. No production DELETE/POST, new testaccount, order, bot activation, preference write, protected FINN runner, provider/content matrix, login/cookie extraction or authenticated user inspection is authorized by this goal. Actual permanent deletion is proven only in explicit disposable local databases, including an empty canonical local schema clone. Public artifact/identity QA does not become real-account deletion acceptance or broad CFO-content acceptance. No native/mobile build is changed.

## Coordination and evidence

The existing CFO release thread must explicitly release its immutable QA/main/deploy slot before this merge/deploy. The admin slot then remains fixed through terminal independent QA, after which Build sends exact finalSHA/trees/workflow evidence and releases it explicitly. Earlier CFO status/evidence is preserved. Later measured deployment/QA evidence stays on a separate evidence branch; no docs-only main redeploy during QA.
