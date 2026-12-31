"""Additive self-assessment tables, deliberately separate from published QA."""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, UniqueConstraint, Index, CheckConstraint, text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from backend.infrastructure.database import Base

class CfoSelfAssessmentCase(Base):
    __tablename__ = 'cfo_self_assessment_cases'
    id = Column(UUID(as_uuid=True), primary_key=True)
    owner_user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    source_run_id = Column(String, ForeignKey('finn_v2_runs.id', ondelete='CASCADE'), nullable=False)
    consent_version = Column(Text, nullable=False)
    consented_at = Column(DateTime(timezone=True), nullable=False)
    source_fingerprint = Column(Text, nullable=False)
    question_sha256 = Column(Text, nullable=False)
    answer_sha256 = Column(Text, nullable=False)
    source_created_at = Column(DateTime(timezone=True), nullable=False)
    source_completed_at = Column(DateTime(timezone=True), nullable=False)
    intake_release_sha = Column(Text)
    configured_model_id = Column(Text)
    question_snapshot = Column(Text)
    answer_snapshot = Column(Text)
    expected_result = Column(Text)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text('NOW()'))
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revision = Column(Integer, nullable=False, server_default=text('0'))
    erased_at = Column(DateTime(timezone=True))
    erase_reason = Column(Text)
    __table_args__ = (
        UniqueConstraint('owner_user_id','source_run_id'),
        Index('ix_cfo_self_cases_owner_created','owner_user_id','created_at','id'),
        Index('ix_cfo_self_cases_expiry','expires_at',postgresql_where=text('erased_at IS NULL')),
        CheckConstraint("consent_version='own_test_material.v1'"),
        CheckConstraint("source_fingerprint ~ '^[0-9a-f]{64}$' AND question_sha256 ~ '^[0-9a-f]{64}$' AND answer_sha256 ~ '^[0-9a-f]{64}$'"),
        CheckConstraint("intake_release_sha IS NULL OR intake_release_sha ~ '^[0-9a-f]{40}$'"),
        CheckConstraint("configured_model_id IS NULL OR configured_model_id ~ '^[A-Za-z][A-Za-z0-9_.:-]{0,79}$'"),
        CheckConstraint('octet_length(question_snapshot)<=32768 AND octet_length(answer_snapshot)<=131072 AND length(expected_result)<=4000'),
        CheckConstraint("revision BETWEEN 0 AND 100 AND expires_at<=source_created_at+INTERVAL '30 days'"),
        CheckConstraint("erase_reason IS NULL OR erase_reason IN ('expired','source_unavailable','withdrawn')"),
        CheckConstraint("(erased_at IS NULL AND question_snapshot IS NOT NULL AND answer_snapshot IS NOT NULL AND erase_reason IS NULL) OR (erased_at IS NOT NULL AND question_snapshot IS NULL AND answer_snapshot IS NULL AND expected_result IS NULL AND erase_reason IS NOT NULL)"),
    )

class CfoSelfAssessmentReview(Base):
    __tablename__ = 'cfo_self_assessment_reviews'
    id = Column(UUID(as_uuid=True), primary_key=True)
    case_id = Column(UUID(as_uuid=True), ForeignKey('cfo_self_assessment_cases.id', ondelete='CASCADE'), nullable=False)
    reviewer_user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    revision = Column(Integer, nullable=False)
    request_id = Column(UUID(as_uuid=True), nullable=False)
    request_sha256 = Column(Text, nullable=False)
    source_fingerprint = Column(Text, nullable=False)
    statuses_json = Column(JSONB, nullable=False)
    notes_json = Column(JSONB, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=False, server_default=text('NOW()'))
    __table_args__ = (
        UniqueConstraint('case_id','revision'), UniqueConstraint('case_id','request_id'),
        Index('ix_cfo_self_reviews_case_revision','case_id','revision'),
        CheckConstraint("revision BETWEEN 1 AND 100 AND request_sha256 ~ '^[0-9a-f]{64}$' AND source_fingerprint ~ '^[0-9a-f]{64}$'"),
        CheckConstraint("jsonb_typeof(statuses_json)='object' AND statuses_json ?& ARRAY['understanding','sources','coaching','presentation'] AND statuses_json-ARRAY['understanding','sources','coaching','presentation']='{}'::jsonb AND (statuses_json->'understanding'='null'::jsonb OR statuses_json->>'understanding' IN ('PASS','FAIL','UNKNOWN','NOT_APPLICABLE')) AND (statuses_json->'sources'='null'::jsonb OR statuses_json->>'sources' IN ('PASS','FAIL','UNKNOWN','NOT_APPLICABLE')) AND (statuses_json->'coaching'='null'::jsonb OR statuses_json->>'coaching' IN ('PASS','FAIL','UNKNOWN','NOT_APPLICABLE')) AND (statuses_json->'presentation'='null'::jsonb OR statuses_json->>'presentation'='UNKNOWN')"),
        CheckConstraint("notes_json='{}'::jsonb OR (jsonb_typeof(notes_json)='object' AND notes_json ?& ARRAY['understanding','sources','coaching','presentation'] AND notes_json-ARRAY['understanding','sources','coaching','presentation']='{}'::jsonb AND jsonb_typeof(notes_json->'understanding')='string' AND length(notes_json->>'understanding')<=2000 AND jsonb_typeof(notes_json->'sources')='string' AND length(notes_json->>'sources')<=2000 AND jsonb_typeof(notes_json->'coaching')='string' AND length(notes_json->>'coaching')<=2000 AND jsonb_typeof(notes_json->'presentation')='string' AND length(notes_json->>'presentation')<=2000)"),
    )
