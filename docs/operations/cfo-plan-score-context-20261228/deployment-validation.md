# Exact deployment and ordinary activation evidence

Definitive main114ede0019f3234d90837d17362ffde9fec83fa9, whole treeb80b658a1043f70a4560ee79c9bfb91bfc5b0f65 matches frozen PR1831 head29ce. PR-CI52391516642 and main-CI52393702431 all five SUCCESS; main first backend11368passed/85 opt-in skips/884.80s, controlled retry skipped. DefaultAutoDeploy52396280445 SUCCESS. Normal verified TLS22:14:08Z both HTTP200/exactSHA/productionok/build22:10:47Z. Full local11453/0skips and primary real-provider18/18 are separately scoped gates.

First ordinary activation52396943690 failed before deploy: manual preflight found no matching successful mainCI. Original runner API payload was not retained, so cause is not established. Immediately repeated public GitHub query shows exact successful pushCI52393702431 and current main114e; unchanged repository validator returns true. Python local urllib trust failed, so default verified curl was used without bypass. No guards, workflow, application code or inputs were modified. One fresh same-input activation52397222212 now passed exactmainCI preflight and is deploying. The failed run is retained, no QA questions or private captures had started.

Activation recipient is the previously validated QA public key; protectedcanaryfalse, ordinarytrue, cap12/four3-turn self-consented conversations. Private recipient remains QA-only. Official LIVE12 is pending successful activation, repeated public identity and explicit READY goal. No main/runtime mutations through official matrix and OFF.

Final activation52397222212 SUCCESS. Repeated normalTLS22:18:33Z both200/exact114e/productionok/build22:16:37Z; remote main exact. Independent ordinaryLIVE12 READY assigned; no content verdict inferred.
