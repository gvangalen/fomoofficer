# Measured release identity

PR1818 merged as main `4111ba28a47ed20306bc55e18e3b8435e54453b4`; fresh fetched fulltree `a722c86a77e810d4a1b84ec373aa199edede73ac` exactly equals frozen55d4 candidate. Backend `a0d2b76703e078b5bf22b5278286ecfe16dc2b3c`; frontend `724dadab577443205da13e8ccb148624d9ad567d`; mobile `4bec3e86caa28f98faafcf505a811d884da67776`; Ops `ced435730162dd020bcff31914b81a7cbc25e68c`; workflows `f7d17cb3a25f01454434255441b792b29e55f35d`.

- Exact PR-CI52002639948: all5SUCCESS, backend10904pass/51skip/911.61s, first attempt, retry skipped.
- Final mainCI52004636231: all5SUCCESS, backend10904pass/51skip/674.29s, first attempt, retry skipped.
- Default AutoDeploy52006068510: SUCCESS. Normal TLS20:46:19Z both200/exact4111/statusok/production/build20:44:27Z. Proof hash `db12ed5f7fade2bc27525b003c2177c14209509c040735248503850198aee63d`.
- Last manual AutoDeploy52006439925: SUCCESS, UI requested exact4111, canaryfalse, capturetrue, budget12 and existing QA recipient. Public proof20:49:11Z both200/exact4111/statusok/production/build20:47:38Z. Proof hash `3e34866a4fe12b9480db996ff157e26e873aa76ffa125a344a66887d545eb43e`. Remote main remains4111; workflow-run and workflow-dispatch metadata list no newer pending applicable deployment.

Only public identity/availability was checked by Build after deployment. Independent ordinary live12 starts under the explicit active goal; no protected fixture/holdout runner or production business action. Earlier quality4/6 and incomplete-profile diagnostic remain negative. Encrypted diagnostic-export workflow is QA-owned, not invoked by Build. These evidence commits affect only docs on the separate evidence branch, never main/runtime.
