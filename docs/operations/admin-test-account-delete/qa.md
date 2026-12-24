# Independent scoped QA — permanent test-account removal, v2

Verdict: NO_BLOCKER_SOURCE for the reviewed permanent-deletion implementation. Earlier archive approval does not apply; the earlier deletion P1 refusal is retained and now closed.

Reviewed deletion-service SHA256:1515b58f2c6aed8beed36515281612ee803ef3aee152a8355a9547e907b961de. Other reviewed source hashes: /tmp/admin-delete-independent-v2-source-hashes.json. Based on ffc03083, dirty implementation at review time; a final application commit and CI/deployment are outside this verdict.

Findings closure:
- P1 audit INSERT trigger: independently reproduced before repair using a new local disposable database. Delete19 succeeded and an AFTER INSERT trigger on system_logs changed owner2. Retested the identical independent probe after repair: deletion returns409 ACCOUNT_DEPENDENCIES and owner2 stays active. The service now checks the explicit audit INSERT event before any mutations, and the fixed25-case PostgreSQL suite includes this regression.
- P3 copy: nl/en/de now correctly describe blocked test accounts without Live data or unfinished work, rather than unused accounts. Used chat/Paper fixtures are covered by the success test.
- Previous modal focus issue remains resolved by the existing OverlayShell, including busy closure blocking. No fresh browser focus observation is claimed.

Checks independently executed on reviewed source:
-25 PostgreSQL adversarial/integration tests passed in5.82s,224warnings. Runner created a new admin_delete_* database on the local mobile PostgreSQL container at127.0.0.1:55434, and dropped it in finally. Covered used chat/Paper deletion, retained anonymized costs, actor audit, foreign owners, SET NULL/cascade paths, RLS, rule/delete/update/insert sideeffects, unknown dependency rollback, Live/in-flight refusal, completed and terminal_failure dispatches, incomplete/leased dispatch refusal and late foreign-reference serialization.
-28 unit/API/admin-privacy/CSRF tests passed in4.69s,140warnings. Explicit acknowledgement is strict booleantrue; omitted/false/string/int/extra fields fail validation. Role/self/protected owners and exact test-domain/confirmation guards covered.
-Display helper manually checked with reserved domains and a normal Hotmail address.
-git diff --check clean.

Scope limits: no production connections, real-account cleanup or browser interaction; no full canonical backend suite/CI or live release acceptance. The broad canonical-schema clone was still a separate pending Build proof at handoff, not this QA's execution. Unknown/oversized/unproven graph shapes deliberately refuse with rollback; this is bounded disposable chat/Paper test-account deletion, not a general customer-data erasure service.
