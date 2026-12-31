"""Explicit own-test snapshots and append-only self review; never a coach path."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from uuid import UUID, uuid4

from sqlalchemy import text
from backend.schemas.cfo_self_assessment_schema import STAGES, RegisterCase, SaveReview
from backend.services.cfo_quality_contract import safe_model, safe_sha
from backend.services.finn_v2_flag_service import FinnV2FlagService

SCHEMA_VERSION = 'cfo_self_assessment.v1'
REDACTED = '[redacted by finn_v2_retention]'
MAX_CASES = 50
MAX_REVISIONS = 100

class SelfAssessmentError(Exception):
    def __init__(self, code, status=409):
        self.code, self.status = code, status
        super().__init__(code)


def now_utc(): return datetime.now(timezone.utc)
def sha(value): return hashlib.sha256(value.encode('utf-8')).hexdigest()
def canonical(value): return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True)
def days_limit(): return min(30, max(0, FinnV2FlagService().message_retention_days()))
def empty_steps(): return {stage: {'status': None, 'note': ''} for stage in STAGES}

def _uuid(value):
    try: return str(UUID(str(value)))
    except (ValueError, TypeError, AttributeError): raise SelfAssessmentError('SELF_CASE_NOT_FOUND', 404) from None


async def erase_case_payloads(db, *, case_id, owner_id, reason):
    changed = await db.execute(text('''UPDATE cfo_self_assessment_cases
 SET question_snapshot=NULL,answer_snapshot=NULL,expected_result=NULL,erased_at=NOW(),erase_reason=:reason
 WHERE id=CAST(:id AS uuid) AND owner_user_id=:uid AND erased_at IS NULL'''),
                               {'id': case_id, 'uid': owner_id, 'reason': reason})
    await db.execute(text('''UPDATE cfo_self_assessment_reviews r SET notes_json='{}'::jsonb
 FROM cfo_self_assessment_cases c WHERE r.case_id=c.id AND c.id=CAST(:id AS uuid)
 AND c.owner_user_id=:uid AND c.erased_at IS NOT NULL AND r.notes_json<>'{}'::jsonb'''), {'id': case_id, 'uid': owner_id})
    return changed.rowcount


async def expire_self_assessments(db, *, message_days):
    """Existing retention transaction owns commit; erase every revision's text."""
    cutoff = now_utc() - timedelta(days=min(30, max(0, message_days)))
    cases = await db.execute(text('''UPDATE cfo_self_assessment_cases c
 SET question_snapshot=NULL,answer_snapshot=NULL,expected_result=NULL,erased_at=NOW(),erase_reason='expired'
 WHERE c.erased_at IS NULL AND (c.expires_at<=NOW() OR c.source_created_at<:cutoff OR EXISTS(
 SELECT 1 FROM finn_v2_runs r WHERE r.id=c.source_run_id AND r.user_id=c.owner_user_id
 AND (r.message IS NULL OR r.message=:redacted OR BTRIM(r.message)='')))'''), {'cutoff': cutoff, 'redacted': REDACTED})
    notes = await db.execute(text('''UPDATE cfo_self_assessment_reviews r SET notes_json='{}'::jsonb
 FROM cfo_self_assessment_cases c WHERE c.id=r.case_id AND c.erased_at IS NOT NULL AND r.notes_json<>'{}'::jsonb'''))
    deleted = await db.execute(text("DELETE FROM cfo_self_assessment_cases WHERE erased_at<NOW()-INTERVAL '90 days'"))
    return {'cases_erased': cases.rowcount, 'review_notes_erased': notes.rowcount, 'tombstones_deleted': deleted.rowcount}


class CfoSelfAssessmentService:
    def __init__(self, db): self.db = db

    async def _source(self, *, run_id, owner_id):
        row = (await self.db.execute(text('''SELECT r.id,r.user_id,r.status,r.visibility,r.interaction_mode,
 r.created_at,r.completed_at,octet_length(r.message) AS question_bytes,
 octet_length(r.response_json->>'content') AS answer_bytes,
 CASE WHEN octet_length(r.message)<=32768 THEN r.message END AS question,
 CASE WHEN jsonb_typeof(r.response_json->'content')='string' AND octet_length(r.response_json->>'content')<=131072 THEN r.response_json->>'content' END AS answer,
 jsonb_typeof(r.response_json->'content') AS answer_type,
 r.response_json->>'mode' AS response_mode,r.response_json->>'proposal_id' AS proposal_id,
 r.response_json->>'confirmation_required' AS confirmation_required,
 jsonb_typeof(r.response_json->'confirmation_required') AS confirmation_type,
 r.quality_metadata_json->>'intake_release_sha' AS intake_release_sha,
 r.quality_metadata_json->>'configured_model_id' AS configured_model_id,
 c.user_id AS contract_owner,jsonb_typeof(c.terminal_projection_json->'response') AS projection_type,
 jsonb_typeof(c.terminal_projection_json->'response'->'content') AS projection_answer_type,
 octet_length(c.terminal_projection_json->'response'->>'content') AS projection_bytes,
 CASE WHEN jsonb_typeof(c.terminal_projection_json->'response'->'content')='string' AND octet_length(c.terminal_projection_json->'response'->>'content')<=131072 THEN c.terminal_projection_json->'response'->>'content' END AS projection_answer,
 c.terminal_projection_json->'response'->>'mode' AS projection_mode,
 c.terminal_projection_json->'response'->>'proposal_id' AS projection_proposal_id,
 c.terminal_projection_json->'response'->>'confirmation_required' AS projection_confirmation,
 jsonb_typeof(c.terminal_projection_json->'response'->'confirmation_required') AS projection_confirmation_type
 FROM finn_v2_runs r LEFT JOIN finn_v2_runtime_contracts c ON c.run_id=r.id
 WHERE r.id=:run AND r.user_id=:uid FOR SHARE OF r'''), {'run': run_id, 'uid': owner_id})).mappings().one_or_none()
        if row is None: raise SelfAssessmentError('SELF_SOURCE_NOT_FOUND', 404)
        if (row['status'] != 'completed' or row['visibility'] != 'visible' or row['interaction_mode'] != 'READ'
                or row['response_mode'] != 'READ' or row['completed_at'] is None or row['answer_type'] != 'string'
                or (row['projection_type'] is not None and (row['projection_type'] != 'object' or row['projection_answer_type'] != 'string'))
                or row['proposal_id'] is not None or row['confirmation_required'] not in (None, 'false')
                or row['confirmation_type'] not in (None, 'null', 'boolean')
                or row['projection_proposal_id'] is not None or row['projection_confirmation'] not in (None, 'false')
                or row['projection_confirmation_type'] not in (None, 'null', 'boolean')
                or (row['contract_owner'] is not None and row['contract_owner'] != owner_id)):
            raise SelfAssessmentError('SELF_SOURCE_INELIGIBLE', 422)
        if (row['question_bytes'] or 0) > 32768 or (row['answer_bytes'] or 0) > 131072 or (row['projection_bytes'] or 0) > 131072:
            raise SelfAssessmentError('SELF_SOURCE_TOO_LARGE', 422)
        if not row['question'] or not row['question'].strip() or row['question'] == REDACTED or not row['answer'] or not row['answer'].strip():
            raise SelfAssessmentError('SELF_SOURCE_TEXT_UNAVAILABLE', 410)
        expires = row['created_at'] + timedelta(days=days_limit())
        if expires <= now_utc(): raise SelfAssessmentError('SELF_SOURCE_EXPIRED', 410)
        if ((row['projection_answer'] is not None and row['projection_answer'] != row['answer'])
                or (row['projection_mode'] is not None and row['projection_mode'] != 'READ')):
            raise SelfAssessmentError('SELF_SOURCE_ANSWER_MISMATCH', 409)
        fingerprint = sha(canonical({'schema_version': SCHEMA_VERSION, 'owner_id': owner_id, 'run_id': run_id,
                                     'question_sha256': sha(row['question']), 'answer_sha256': sha(row['answer']),
                                     'completed_at': row['completed_at'].astimezone(timezone.utc).isoformat()}))
        return dict(row), fingerprint, expires

    async def _case(self, *, case_id, owner_id, lock=False):
        case_id = _uuid(case_id)
        # Never take a case lock before its source lock. Old/new source writers
        # acquire run -> privacy-trigger case, and review CAS uses that order too.
        header = (await self.db.execute(text('''SELECT source_run_id,erased_at,expires_at
 FROM cfo_self_assessment_cases WHERE id=CAST(:id AS uuid) AND owner_user_id=:uid'''),
                                       {'id': case_id, 'uid': owner_id})).mappings().one_or_none()
        if header is None: raise SelfAssessmentError('SELF_CASE_NOT_FOUND', 404)
        if header['erased_at'] is not None or header['expires_at'] <= now_utc(): raise SelfAssessmentError('SELF_CASE_EXPIRED', 410)
        try:
            _, fingerprint, _ = await self._source(run_id=header['source_run_id'], owner_id=owner_id)
        except SelfAssessmentError as exc:
            raise SelfAssessmentError('SELF_CASE_SOURCE_UNAVAILABLE', 410) from None
        row = (await self.db.execute(text('''SELECT * FROM cfo_self_assessment_cases
 WHERE id=CAST(:id AS uuid) AND owner_user_id=:uid''' + (' FOR UPDATE' if lock else '')),
                                    {'id': case_id, 'uid': owner_id})).mappings().one_or_none()
        if row is None: raise SelfAssessmentError('SELF_CASE_NOT_FOUND', 404)
        if row['erased_at'] is not None or row['expires_at'] <= now_utc(): raise SelfAssessmentError('SELF_CASE_EXPIRED', 410)
        if fingerprint != row['source_fingerprint']: raise SelfAssessmentError('SELF_CASE_SOURCE_UNAVAILABLE', 410)
        return dict(row)

    async def list_cases(self, *, owner_id, limit=20, offset=0):
        if type(limit) is not int or not 1 <= limit <= 50 or type(offset) is not int or not 0 <= offset <= 10000:
            raise SelfAssessmentError('SELF_FILTER_INVALID', 422)
        params = {'uid': owner_id, 'cutoff': now_utc()-timedelta(days=days_limit()), 'redacted': REDACTED, 'limit': limit, 'offset': offset}
        where = '''c.owner_user_id=:uid AND c.erased_at IS NULL AND c.expires_at>NOW() AND r.created_at>=:cutoff
 AND r.message IS NOT NULL AND r.message<>:redacted AND BTRIM(r.message)<>''
 AND r.user_id=c.owner_user_id AND r.status='completed' AND r.visibility='visible' AND r.interaction_mode='READ' '''
        total = (await self.db.execute(text('SELECT count(*) FROM cfo_self_assessment_cases c JOIN finn_v2_runs r ON r.id=c.source_run_id WHERE '+where), params)).scalar_one()
        rows = (await self.db.execute(text('''SELECT c.id AS case_id,c.source_run_id,c.source_completed_at,c.created_at,c.expires_at,c.revision
 FROM cfo_self_assessment_cases c JOIN finn_v2_runs r ON r.id=c.source_run_id WHERE '''+where+
                                           ' ORDER BY c.created_at DESC,c.id LIMIT :limit OFFSET :offset'), params)).mappings().all()
        return {'items': [{**dict(row), 'assessment_state': 'SAVED' if row['revision'] else 'UNREVIEWED'} for row in rows],
                'total': total, 'limit': limit, 'offset': offset}

    async def register(self, *, owner_id, payload: RegisterCase):
        # Serialize the small own-case budget and same-owner source registration.
        owner = (await self.db.execute(text("SELECT id FROM users WHERE id=:uid AND role='admin' FOR UPDATE"), {'uid': owner_id})).scalar_one_or_none()
        if owner is None: raise SelfAssessmentError('SELF_ADMIN_REQUIRED', 403)
        source, fingerprint, expires = await self._source(run_id=payload.source_run_id, owner_id=owner_id)
        existing = (await self.db.execute(text('''SELECT id,source_fingerprint,expected_result,erased_at
 FROM cfo_self_assessment_cases WHERE owner_user_id=:uid AND source_run_id=:run'''), {'uid': owner_id, 'run': payload.source_run_id})).mappings().one_or_none()
        if existing:
            if existing['erased_at'] is not None: raise SelfAssessmentError('SELF_CASE_WITHDRAWN', 410)
            if existing['source_fingerprint'] != fingerprint or existing['expected_result'] != payload.expected_result:
                raise SelfAssessmentError('SELF_CASE_ALREADY_BOUND', 409)
            return await self.detail(case_id=existing['id'], owner_id=owner_id)
        count = (await self.db.execute(text('''SELECT count(*) FROM cfo_self_assessment_cases
 WHERE owner_user_id=:uid AND erased_at IS NULL AND expires_at>NOW()'''), {'uid': owner_id})).scalar_one()
        if count >= MAX_CASES: raise SelfAssessmentError('SELF_CASE_LIMIT', 409)
        case_id = str(uuid4())
        await self.db.execute(text('''INSERT INTO cfo_self_assessment_cases(id,owner_user_id,source_run_id,consent_version,consented_at,source_fingerprint,
 question_sha256,answer_sha256,source_created_at,source_completed_at,intake_release_sha,configured_model_id,
 question_snapshot,answer_snapshot,expected_result,expires_at)
 VALUES(CAST(:id AS uuid),:uid,:run,'own_test_material.v1',NOW(),:fingerprint,:question_sha,:answer_sha,:source_created,:source_completed,:release,:model,
 :question,:answer,:expected,:expires)'''), {'id': case_id, 'uid': owner_id, 'run': payload.source_run_id, 'fingerprint': fingerprint,
                                           'question_sha': sha(source['question']), 'answer_sha': sha(source['answer']),
                                           'source_created': source['created_at'], 'source_completed': source['completed_at'],
                                           'release': safe_sha(source['intake_release_sha']), 'model': safe_model(source['configured_model_id']),
                                           'question': source['question'], 'answer': source['answer'], 'expected': payload.expected_result, 'expires': expires})
        await self.db.commit()
        return await self.detail(case_id=case_id, owner_id=owner_id)

    def _review_dto(self, row):
        return {'revision': row['revision'], 'reviewed_at': row['reviewed_at'], 'reviewer_user_id': row['reviewer_user_id'],
                'steps': {stage: {'status': row['statuses_json'][stage], 'note': row['notes_json'].get(stage, '')} for stage in STAGES}}

    async def detail(self, *, case_id, owner_id):
        case = await self._case(case_id=case_id, owner_id=owner_id)
        rows = (await self.db.execute(text('''SELECT revision,reviewed_at,reviewer_user_id,statuses_json,notes_json
 FROM cfo_self_assessment_reviews WHERE case_id=CAST(:id AS uuid) ORDER BY revision LIMIT 101'''), {'id': str(case['id'])})).mappings().all()
        if len(rows) > MAX_REVISIONS: raise SelfAssessmentError('SELF_HISTORY_UNAVAILABLE', 503)
        history = [self._review_dto(row) for row in rows]
        if len(history) != case['revision']: raise SelfAssessmentError('SELF_HISTORY_UNAVAILABLE', 503)
        review = history[-1] if history else {'revision': 0, 'reviewed_at': None, 'reviewer_user_id': None, 'steps': empty_steps()}
        return {'schema_version': SCHEMA_VERSION, 'case_id': case['id'], 'source_run_id': case['source_run_id'],
                'source_completed_at': case['source_completed_at'], 'created_at': case['created_at'], 'expires_at': case['expires_at'],
                'source_fingerprint': case['source_fingerprint'], 'question': case['question_snapshot'], 'answer': case['answer_snapshot'],
                'expected_result': case['expected_result'], 'source': {'intake_release_sha': case['intake_release_sha'],
                    'configured_model_id': case['configured_model_id'], 'actual_model_id': None, 'server_text_only': True},
                'publication_evidence': 'UNAVAILABLE', 'consent_version': case['consent_version'], 'consented_at': case['consented_at'], 'revision': case['revision'], 'review': review, 'history': history}

    async def save_review(self, *, case_id, owner_id, payload: SaveReview):
        # Owner FK insert cannot race owner deletion in the inverse lock order.
        owner = (await self.db.execute(text("SELECT id FROM users WHERE id=:uid AND role='admin' FOR SHARE"), {'uid': owner_id})).scalar_one_or_none()
        if owner is None: raise SelfAssessmentError('SELF_ADMIN_REQUIRED', 403)
        case = await self._case(case_id=case_id, owner_id=owner_id, lock=True)
        digest = sha(canonical(payload.model_dump(mode='json', exclude={'request_id'})))
        previous = (await self.db.execute(text('''SELECT request_sha256 FROM cfo_self_assessment_reviews
 WHERE case_id=CAST(:id AS uuid) AND request_id=CAST(:request AS uuid)'''), {'id': str(case['id']), 'request': str(payload.request_id)})).scalar_one_or_none()
        if previous is not None:
            if previous != digest: raise SelfAssessmentError('SELF_REQUEST_REUSED', 409)
            return await self.detail(case_id=case['id'], owner_id=owner_id)
        if payload.source_fingerprint != case['source_fingerprint']: raise SelfAssessmentError('SELF_SOURCE_CHANGED', 409)
        if payload.expected_revision != case['revision']: raise SelfAssessmentError('SELF_REVISION_CONFLICT', 409)
        if case['revision'] >= MAX_REVISIONS: raise SelfAssessmentError('SELF_REVISION_LIMIT', 409)
        grades = {stage: getattr(payload.steps, stage).status for stage in STAGES}
        notes = {stage: getattr(payload.steps, stage).note for stage in STAGES}
        await self.db.execute(text('''INSERT INTO cfo_self_assessment_reviews(id,case_id,reviewer_user_id,revision,
 request_id,request_sha256,source_fingerprint,statuses_json,notes_json)
 VALUES(CAST(:review AS uuid),CAST(:id AS uuid),:uid,:revision,CAST(:request AS uuid),:digest,:fingerprint,CAST(:grades AS jsonb),CAST(:notes AS jsonb))'''),
                              {'review': str(uuid4()), 'id': str(case['id']), 'uid': owner_id, 'revision': case['revision']+1,
                               'request': str(payload.request_id), 'digest': digest, 'fingerprint': case['source_fingerprint'],
                               'grades': canonical(grades), 'notes': canonical(notes)})
        await self.db.execute(text('UPDATE cfo_self_assessment_cases SET revision=revision+1 WHERE id=CAST(:id AS uuid) AND owner_user_id=:uid'), {'id': str(case['id']), 'uid': owner_id})
        await self.db.commit()
        return await self.detail(case_id=case['id'], owner_id=owner_id)

    async def withdraw(self, *, case_id, owner_id):
        case_id = _uuid(case_id)
        found = (await self.db.execute(text('SELECT id FROM cfo_self_assessment_cases WHERE id=CAST(:id AS uuid) AND owner_user_id=:uid FOR UPDATE'), {'id': case_id, 'uid': owner_id})).scalar_one_or_none()
        if found is None: raise SelfAssessmentError('SELF_CASE_NOT_FOUND', 404)
        await erase_case_payloads(self.db, case_id=case_id, owner_id=owner_id, reason='withdrawn')
        await self.db.commit()
        return {'withdrawn': True}
