# Self assessment API v1 — implementation contract

All paths have prefix `/api/admin/cfo-quality/self-assessment`. Existing authenticated admin role AND current owner apply everywhere. Foreign/missing IDs return404. Existing cookie-CSRF middleware and private no-store apply; no exemptions. No conversation or ordinary run search/list.

- `GET /cases?limit=20&offset=0` (`1..50`, `0..10000`): `{items,total,limit,offset}`. Items contain only `case_id,source_run_id,source_completed_at,created_at,expires_at,revision,assessment_state` (`UNREVIEWED|SAVED`). Only previously explicitly registered own cases, not ordinary private conversations. Expired/withdrawn/unavailable-source cases are not listed.
- `POST /cases`: `{source_run_id:string,own_test_material_consent:true,expected_result:null|string}`; expected result max4000characters. Server verifies exact own completed visible READ with nonempty/nonredacted source and creates one immutable source snapshot. No question/answer/owner upload. Returns Detail; exact duplicate returns existing unchanged case. No model call or new FINN run.
- `GET /cases/{case_id}`: Detail.
- `POST /cases/{case_id}/reviews`: `{expected_revision:int>=0,request_id:UUID,source_fingerprint:64hex,steps:Steps}`. Partial outcomes may remainnull. Exact same request_id/body is an idempotent replay; reused ID with different body or stale CAS is409. New review appends a revision and advancescase revision atomically. Returns Detail.
- `DELETE /cases/{case_id}`: own withdrawal physically erases snapshot, expected result and every revision's notes; returns `{withdrawn:true}`.

`Steps` always has four keys `understanding,sources,coaching,presentation`; each is `{status:null|"PASS"|"FAIL"|"UNKNOWN"|"NOT_APPLICABLE",note:string}` (max2000characters each). `null` means UNREVIEWED and is distinct from reviewed UNKNOWN. While trusted original/delivery proof is unavailable, presentation may only benull orUNKNOWN; all other grades rejected. Notes are ordinary escapedtext, no HTML/Markdown interpretation.

Detail is flat:

```
{
  schema_version:"cfo_self_assessment.v1",
  case_id:UUID, source_run_id:string,
  source_completed_at:ISO, created_at:ISO, expires_at:ISO,
  source_fingerprint:64hex,
  question:string, answer:string, expected_result:null|string,
  source:{intake_release_sha:null|40hex,configured_model_id:null|string,actual_model_id:null,server_text_only:true},
  publication_evidence:"UNAVAILABLE",consent_version:"own_test_material.v1",consented_at:ISO,
  revision:0,
  review:{revision:0,reviewed_at:null,reviewer_user_id:null,steps:Steps},
  history:[]
}
```

Saved `review`/history entries have server-owned reviewer/time and revision>=1. `history` is ascending immutable revision history, capped at100revisions percase; aftercap save409, no quiet truncation. No automatic selfreview inclusion in published-QA metrics/dataset. A different FINN run registers as a separate case with revision0/allnull outcomes.

Question cap32768UTF8bytes, complete answer cap131072UTF8bytes; oversize is rejected, never truncated. Expected result4000characters. One immutable snapshotfingerprint binds owner, exact run, exact full question/answer and sourcecompletion. Copy deadline is source run.created_at + current FINN_V2_MESSAGE_RETENTION_DAYS (default30), never reset on review. At readtime expired/redacted/missing-source text is unavailable; canonicalmaintenance erases all copied snapshot/expected/notes, across all revisions. Owner/run deletion cascades; explicit withdrawal also erases alltexts. Minimal auditmetadata may remain without content. Source/model/runtime execution/auth/publication semantics remain unchanged.

Storage caps:50activecases perowner;100append-onlyreviews percase; body65536bytes. All copied text/notes expire at source.created_at + min(30,max(0,current FINN_V2_MESSAGE_RETENTION_DAYS)); a shorter existing policy takes precedence. Expired minimal nontext tombstones are removed90days after erasure; normal owner/run deletion cascades immediately. Consent version/time are server-derived on designation. No public rollout or model flags are added.

Privacy old-writer compatibility: an additive source-row trigger erases registered copied text/expected result and all historical notes in the same transaction when a previously completed visible READ question/answer/ownership/status/completion is changed or redacted. It never rewrites the source run, calls a model or alters delivery. Schemahealth requires all four privacy/immutability triggers enabled; rollback retains this additive schema. Ordinary metadata updates/nonterminal runs do not invoke the trigger.

Lock order for saves is owner → source run → case (CAS), consistent with source-row erasure. Registered source becoming ineligible is a fixed410unavailable; registration of an ineligible own run remains422. Only JSON-string answers are eligible, never object/number coercion. Projection response changes also physically erase any registered copies; projection is never exposed as raw payload or treated as delivery proof.
