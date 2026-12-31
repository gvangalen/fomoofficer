"""Add owner-designated self assessments; no existing run or QA row is changed."""
SQL = r"""
CREATE TABLE IF NOT EXISTS cfo_self_assessment_cases (
 id uuid PRIMARY KEY,
 owner_user_id integer NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 source_run_id varchar NOT NULL REFERENCES finn_v2_runs(id) ON DELETE CASCADE,
 consent_version text NOT NULL CHECK(consent_version='own_test_material.v1'),
 consented_at timestamptz NOT NULL,
 source_fingerprint text NOT NULL CHECK(source_fingerprint ~ '^[0-9a-f]{64}$'),
 question_sha256 text NOT NULL CHECK(question_sha256 ~ '^[0-9a-f]{64}$'),
 answer_sha256 text NOT NULL CHECK(answer_sha256 ~ '^[0-9a-f]{64}$'),
 source_created_at timestamptz NOT NULL,
 source_completed_at timestamptz NOT NULL,
 intake_release_sha text CHECK(intake_release_sha IS NULL OR intake_release_sha ~ '^[0-9a-f]{40}$'),
 configured_model_id text CHECK(configured_model_id IS NULL OR configured_model_id ~ '^[A-Za-z][A-Za-z0-9_.:-]{0,79}$'),
 question_snapshot text CHECK(octet_length(question_snapshot)<=32768),
 answer_snapshot text CHECK(octet_length(answer_snapshot)<=131072),
 expected_result text CHECK(length(expected_result)<=4000),
 created_at timestamptz NOT NULL DEFAULT now(),
 expires_at timestamptz NOT NULL,
 revision integer NOT NULL DEFAULT 0 CHECK(revision BETWEEN 0 AND 100),
 erased_at timestamptz,
 erase_reason text CHECK(erase_reason IS NULL OR erase_reason IN ('expired','source_unavailable','withdrawn')),
 UNIQUE(owner_user_id,source_run_id),
 CHECK((erased_at IS NULL AND question_snapshot IS NOT NULL AND answer_snapshot IS NOT NULL AND erase_reason IS NULL)
 OR (erased_at IS NOT NULL AND question_snapshot IS NULL AND answer_snapshot IS NULL AND expected_result IS NULL AND erase_reason IS NOT NULL)),
 CHECK(expires_at<=source_created_at+INTERVAL '30 days')
);
CREATE INDEX IF NOT EXISTS ix_cfo_self_cases_owner_created ON cfo_self_assessment_cases(owner_user_id,created_at,id);
CREATE INDEX IF NOT EXISTS ix_cfo_self_cases_expiry ON cfo_self_assessment_cases(expires_at) WHERE erased_at IS NULL;
CREATE TABLE IF NOT EXISTS cfo_self_assessment_reviews (
 id uuid PRIMARY KEY,
 case_id uuid NOT NULL REFERENCES cfo_self_assessment_cases(id) ON DELETE CASCADE,
 reviewer_user_id integer NOT NULL REFERENCES users(id) ON DELETE CASCADE,
 revision integer NOT NULL CHECK(revision BETWEEN 1 AND 100),
 request_id uuid NOT NULL,
 request_sha256 text NOT NULL CHECK(request_sha256 ~ '^[0-9a-f]{64}$'),
 source_fingerprint text NOT NULL CHECK(source_fingerprint ~ '^[0-9a-f]{64}$'),
 statuses_json jsonb NOT NULL,
 notes_json jsonb NOT NULL,
 reviewed_at timestamptz NOT NULL DEFAULT now(),
 UNIQUE(case_id,revision), UNIQUE(case_id,request_id),
 CHECK(jsonb_typeof(statuses_json)='object' AND statuses_json ?& ARRAY['understanding','sources','coaching','presentation']
 AND statuses_json-ARRAY['understanding','sources','coaching','presentation']='{}'::jsonb
 AND (statuses_json->'understanding'='null'::jsonb OR statuses_json->>'understanding' IN ('PASS','FAIL','UNKNOWN','NOT_APPLICABLE'))
 AND (statuses_json->'sources'='null'::jsonb OR statuses_json->>'sources' IN ('PASS','FAIL','UNKNOWN','NOT_APPLICABLE'))
 AND (statuses_json->'coaching'='null'::jsonb OR statuses_json->>'coaching' IN ('PASS','FAIL','UNKNOWN','NOT_APPLICABLE'))
 AND (statuses_json->'presentation'='null'::jsonb OR statuses_json->>'presentation'='UNKNOWN')),
 CHECK(notes_json='{}'::jsonb OR (jsonb_typeof(notes_json)='object'
 AND notes_json ?& ARRAY['understanding','sources','coaching','presentation']
 AND notes_json-ARRAY['understanding','sources','coaching','presentation']='{}'::jsonb
 AND jsonb_typeof(notes_json->'understanding')='string' AND length(notes_json->>'understanding')<=2000
 AND jsonb_typeof(notes_json->'sources')='string' AND length(notes_json->>'sources')<=2000
 AND jsonb_typeof(notes_json->'coaching')='string' AND length(notes_json->>'coaching')<=2000
 AND jsonb_typeof(notes_json->'presentation')='string' AND length(notes_json->>'presentation')<=2000))
);
CREATE INDEX IF NOT EXISTS ix_cfo_self_reviews_case_revision ON cfo_self_assessment_reviews(case_id,revision);
CREATE OR REPLACE FUNCTION cfo_self_case_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 IF TG_OP='DELETE' THEN
  IF OLD.erased_at IS NOT NULL OR NOT EXISTS(SELECT 1 FROM users WHERE id=OLD.owner_user_id)
   OR NOT EXISTS(SELECT 1 FROM finn_v2_runs WHERE id=OLD.source_run_id) THEN RETURN OLD; END IF;
  RAISE EXCEPTION 'self_case_delete_requires_withdrawal';
 END IF;
 IF OLD.erased_at IS NOT NULL THEN RAISE EXCEPTION 'self_case_erased'; END IF;
 IF NEW.erased_at IS NOT NULL THEN
  IF NEW.question_snapshot IS NOT NULL OR NEW.answer_snapshot IS NOT NULL OR NEW.expected_result IS NOT NULL
   OR (to_jsonb(NEW)-ARRAY['question_snapshot','answer_snapshot','expected_result','erased_at','erase_reason'])
    IS DISTINCT FROM (to_jsonb(OLD)-ARRAY['question_snapshot','answer_snapshot','expected_result','erased_at','erase_reason'])
   THEN RAISE EXCEPTION 'self_case_erasure_invalid'; END IF;
  RETURN NEW;
 END IF;
 IF NEW.revision<>OLD.revision+1 OR (to_jsonb(NEW)-'revision') IS DISTINCT FROM (to_jsonb(OLD)-'revision')
  THEN RAISE EXCEPTION 'self_case_immutable'; END IF;
 RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION cfo_self_review_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE owner_id integer; fingerprint text; erased timestamptz;
BEGIN
 IF TG_OP='INSERT' THEN
  SELECT owner_user_id,source_fingerprint,erased_at INTO owner_id,fingerprint,erased FROM cfo_self_assessment_cases WHERE id=NEW.case_id;
  IF owner_id IS DISTINCT FROM NEW.reviewer_user_id OR fingerprint IS DISTINCT FROM NEW.source_fingerprint OR erased IS NOT NULL
   THEN RAISE EXCEPTION 'self_review_binding_invalid'; END IF;
  RETURN NEW;
 END IF;
 IF TG_OP='DELETE' THEN
  IF NOT EXISTS(SELECT 1 FROM users WHERE id=OLD.reviewer_user_id)
   OR NOT EXISTS(SELECT 1 FROM cfo_self_assessment_cases WHERE id=OLD.case_id AND erased_at IS NULL) THEN RETURN OLD; END IF;
  RAISE EXCEPTION 'self_review_immutable';
 END IF;
 IF NEW.notes_json<>'{}'::jsonb OR (to_jsonb(NEW)-'notes_json') IS DISTINCT FROM (to_jsonb(OLD)-'notes_json')
  OR NOT EXISTS(SELECT 1 FROM cfo_self_assessment_cases WHERE id=OLD.case_id AND erased_at IS NOT NULL)
  THEN RAISE EXCEPTION 'self_review_immutable'; END IF;
 RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION cfo_self_source_erasure() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 UPDATE cfo_self_assessment_cases SET question_snapshot=NULL,answer_snapshot=NULL,expected_result=NULL,
  erased_at=NOW(),erase_reason='source_unavailable'
 WHERE source_run_id=OLD.id AND owner_user_id=OLD.user_id AND erased_at IS NULL;
 UPDATE cfo_self_assessment_reviews r SET notes_json='{}'::jsonb
 FROM cfo_self_assessment_cases c WHERE r.case_id=c.id AND c.source_run_id=OLD.id
  AND c.owner_user_id=OLD.user_id AND c.erased_at IS NOT NULL AND r.notes_json<>'{}'::jsonb;
 RETURN NEW;
END $$;
CREATE OR REPLACE FUNCTION cfo_self_projection_erasure() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 -- Serialize source -> case even when an old writer first updates its contract.
 PERFORM 1 FROM finn_v2_runs WHERE id=OLD.run_id AND user_id=OLD.user_id FOR UPDATE;
 UPDATE cfo_self_assessment_cases SET question_snapshot=NULL,answer_snapshot=NULL,expected_result=NULL,
  erased_at=NOW(),erase_reason='source_unavailable'
 WHERE source_run_id=OLD.run_id AND owner_user_id=OLD.user_id AND erased_at IS NULL;
 UPDATE cfo_self_assessment_reviews r SET notes_json='{}'::jsonb
 FROM cfo_self_assessment_cases c WHERE r.case_id=c.id AND c.source_run_id=OLD.run_id
  AND c.owner_user_id=OLD.user_id AND c.erased_at IS NOT NULL AND r.notes_json<>'{}'::jsonb;
 RETURN NEW;
END $$;
DO $$ BEGIN
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='finn_v2_runtime_contracts'::regclass AND tgname='cfo_self_projection_erasure_trg') THEN
 CREATE TRIGGER cfo_self_projection_erasure_trg AFTER UPDATE OF terminal_projection_json,user_id,run_id ON finn_v2_runtime_contracts
 FOR EACH ROW WHEN (OLD.terminal_projection_json->'response'->'content' IS DISTINCT FROM NEW.terminal_projection_json->'response'->'content'
 OR OLD.terminal_projection_json->'response'->'mode' IS DISTINCT FROM NEW.terminal_projection_json->'response'->'mode'
 OR OLD.terminal_projection_json->'response'->'proposal_id' IS DISTINCT FROM NEW.terminal_projection_json->'response'->'proposal_id'
 OR OLD.terminal_projection_json->'response'->'confirmation_required' IS DISTINCT FROM NEW.terminal_projection_json->'response'->'confirmation_required'
 OR OLD.user_id IS DISTINCT FROM NEW.user_id OR OLD.run_id IS DISTINCT FROM NEW.run_id)
 EXECUTE FUNCTION cfo_self_projection_erasure(); END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='finn_v2_runs'::regclass AND tgname='cfo_self_source_erasure_trg') THEN
 CREATE TRIGGER cfo_self_source_erasure_trg AFTER UPDATE OF message,response_json,user_id,status,visibility,interaction_mode,completed_at,created_at ON finn_v2_runs
 FOR EACH ROW WHEN (OLD.status='completed' AND OLD.visibility='visible' AND OLD.interaction_mode='READ' AND (
 OLD.message IS DISTINCT FROM NEW.message OR OLD.response_json->'content' IS DISTINCT FROM NEW.response_json->'content'
 OR OLD.response_json->'mode' IS DISTINCT FROM NEW.response_json->'mode'
 OR OLD.response_json->'proposal_id' IS DISTINCT FROM NEW.response_json->'proposal_id'
 OR OLD.response_json->'confirmation_required' IS DISTINCT FROM NEW.response_json->'confirmation_required'
 OR OLD.user_id IS DISTINCT FROM NEW.user_id OR OLD.status IS DISTINCT FROM NEW.status OR OLD.visibility IS DISTINCT FROM NEW.visibility
 OR OLD.interaction_mode IS DISTINCT FROM NEW.interaction_mode OR OLD.completed_at IS DISTINCT FROM NEW.completed_at OR OLD.created_at IS DISTINCT FROM NEW.created_at))
 EXECUTE FUNCTION cfo_self_source_erasure(); END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='cfo_self_assessment_cases'::regclass AND tgname='cfo_self_case_immutable_trg') THEN
 CREATE TRIGGER cfo_self_case_immutable_trg BEFORE UPDATE OR DELETE ON cfo_self_assessment_cases FOR EACH ROW EXECUTE FUNCTION cfo_self_case_immutable(); END IF;
 IF NOT EXISTS(SELECT 1 FROM pg_trigger WHERE tgrelid='cfo_self_assessment_reviews'::regclass AND tgname='cfo_self_review_immutable_trg') THEN
 CREATE TRIGGER cfo_self_review_immutable_trg BEFORE INSERT OR UPDATE OR DELETE ON cfo_self_assessment_reviews FOR EACH ROW EXECUTE FUNCTION cfo_self_review_immutable(); END IF;
END $$;
"""
