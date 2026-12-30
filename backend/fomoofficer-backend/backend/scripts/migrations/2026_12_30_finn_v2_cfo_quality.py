"""Additive text-free quality provenance and immutable QA import registry.

No existing rows are updated, and historical source/model provenance is not inferred.
Run before new ORM code; old writers tolerate the nullable column.
"""
SQL = r"""
ALTER TABLE finn_v2_runs ADD COLUMN IF NOT EXISTS quality_metadata_json JSONB;
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_constraint WHERE conrelid='finn_v2_runs'::regclass AND conname='ck_finn_quality_metadata') THEN
 ALTER TABLE finn_v2_runs ADD CONSTRAINT ck_finn_quality_metadata CHECK (
  quality_metadata_json IS NULL OR (
   jsonb_typeof(quality_metadata_json)='object'
   AND quality_metadata_json - ARRAY['schema_version','intake_release_sha','configured_model_id']::text[] = '{}'::jsonb
   AND quality_metadata_json ? 'schema_version'
   AND jsonb_typeof(quality_metadata_json->'schema_version')='string'
   AND quality_metadata_json->>'schema_version'='cfo_quality_intake.v1'
   AND (NOT (quality_metadata_json ? 'intake_release_sha') OR jsonb_typeof(quality_metadata_json->'intake_release_sha') IN ('null','string'))
   AND (NOT (quality_metadata_json ? 'configured_model_id') OR jsonb_typeof(quality_metadata_json->'configured_model_id') IN ('null','string'))
   AND (quality_metadata_json->>'intake_release_sha' IS NULL OR quality_metadata_json->>'intake_release_sha' ~ '^[0-9a-f]{40}$')
   AND (quality_metadata_json->>'configured_model_id' IS NULL OR quality_metadata_json->>'configured_model_id' ~ '^[A-Za-z][A-Za-z0-9_.:-]{0,79}$')
  ));
 END IF;
END $$;
CREATE INDEX IF NOT EXISTS ix_finn_quality_created ON finn_v2_runs(created_at,id);
CREATE INDEX IF NOT EXISTS ix_finn_quality_release_created ON finn_v2_runs((quality_metadata_json->>'intake_release_sha'),created_at,id);
CREATE TABLE IF NOT EXISTS cfo_quality_review_batches (
 batch_id UUID PRIMARY KEY,
 revision INTEGER NOT NULL CHECK(revision>0),
 supersedes_batch_id UUID UNIQUE REFERENCES cfo_quality_review_batches(batch_id),
 dataset TEXT NOT NULL CHECK(dataset IN ('qa','synthetic')),
 method TEXT NOT NULL CHECK(method IN ('independent_qa','human_review','synthetic_test')),
 evaluation_set_sha256 TEXT CHECK(evaluation_set_sha256 IS NULL OR evaluation_set_sha256 ~ '^[0-9a-f]{64}$'),
 release_sha TEXT NOT NULL CHECK(release_sha ~ '^[0-9a-f]{40}$'),
 rubric_version TEXT NOT NULL CHECK(rubric_version='four_stage.v1'),
 observed_at TIMESTAMPTZ NOT NULL,
 observed_precision TEXT NOT NULL CHECK(observed_precision IN ('day','instant')),
 CHECK(observed_precision<>'day' OR observed_at=(date_trunc('day',observed_at AT TIME ZONE 'UTC') AT TIME ZONE 'UTC')),
 selected_questions INTEGER NOT NULL CHECK(selected_questions BETWEEN 1 AND 1000),
 manifest_sha256 TEXT NOT NULL UNIQUE CHECK(manifest_sha256 ~ '^[0-9a-f]{64}$'),
 report_sha256 TEXT NOT NULL CHECK(report_sha256 ~ '^[0-9a-f]{64}$'),
 evidence_commit_sha TEXT NOT NULL CHECK(evidence_commit_sha ~ '^[0-9a-f]{40}$'),
 cases_json JSONB CHECK(cases_json IS NULL OR (jsonb_typeof(cases_json)='array' AND jsonb_array_length(cases_json)=selected_questions AND octet_length(cases_json::text)<=2000000)),
 expired_at TIMESTAMPTZ,
 imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_cfo_quality_batch_period ON cfo_quality_review_batches(observed_at,dataset,release_sha);
CREATE OR REPLACE FUNCTION cfo_quality_review_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='UPDATE' THEN
  IF OLD.imported_at < NOW()-INTERVAL '90 days' AND OLD.expired_at IS NULL
   AND NEW.expired_at IS NOT NULL AND NEW.cases_json IS NULL
   AND (to_jsonb(NEW)-ARRAY['cases_json','expired_at'])=(to_jsonb(OLD)-ARRAY['cases_json','expired_at'])
  THEN RETURN NEW; END IF;
  RAISE EXCEPTION 'quality_review_append_only';
 END IF;
 IF OLD.imported_at >= NOW()-INTERVAL '90 days' THEN RAISE EXCEPTION 'quality_review_retention_not_elapsed'; END IF;
 RETURN OLD;
END $$;
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='cfo_quality_review_batches'::regclass AND tgname='cfo_quality_review_immutable_trg') THEN
 CREATE TRIGGER cfo_quality_review_immutable_trg BEFORE UPDATE OR DELETE ON cfo_quality_review_batches FOR EACH ROW EXECUTE FUNCTION cfo_quality_review_immutable();
 END IF;
END $$;
"""
