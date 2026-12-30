"""Closed, text-free offline quality review contract; no user-content import."""
from datetime import datetime
from enum import Enum
import re
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator, model_validator

RUBRIC_VERSION = 'four_stage.v1'
SCHEMA_VERSION = 'cfo_quality.v1'
STAGES = ('understanding', 'sources', 'coaching', 'presentation')
STATUSES = ('PASS', 'FAIL', 'UNKNOWN', 'NOT_APPLICABLE')
REASONS = frozenset({'verified', 'not_reviewed', 'missing_evidence', 'not_applicable',
 'question_misunderstood', 'wrong_source', 'source_incomplete', 'source_scope_mismatch',
 'unsupported_claim', 'answer_incomplete', 'answer_unclear', 'publication_mismatch',
 'display_incorrect', 'technical_failure'})

class ClosedModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class QualityStep(ClosedModel):
    status: str
    reason_code: str

    @model_validator(mode='after')
    def valid_status_reason(self):
        if self.status not in STATUSES or self.reason_code not in REASONS:
            raise ValueError('quality_status_or_reason_invalid')
        if self.status == 'PASS' and self.reason_code != 'verified':
            raise ValueError('pass_requires_verified_reason')
        if self.status == 'NOT_APPLICABLE' and self.reason_code != 'not_applicable':
            raise ValueError('not_applicable_reason_required')
        if self.status == 'FAIL' and self.reason_code in {'verified','not_reviewed','missing_evidence','not_applicable'}:
            raise ValueError('failure_reason_required')
        if self.status == 'UNKNOWN' and self.reason_code not in {'not_reviewed','missing_evidence'}:
            raise ValueError('unknown_reason_required')
        return self

class QualityCase(ClosedModel):
    case_key: str = Field(pattern=r'^[A-Za-z][A-Za-z0-9_.-]{0,31}$')
    understanding: QualityStep
    sources: QualityStep
    coaching: QualityStep
    presentation: QualityStep

class QualityProvenance(ClosedModel):
    report_sha256: str = Field(pattern=r'^[0-9a-f]{64}$')
    evidence_commit_sha: str = Field(pattern=r'^[0-9a-f]{40}$')

class QualityBatchManifest(ClosedModel):
    schema_version: str
    rubric_version: str
    batch_id: UUID
    revision: StrictInt = Field(ge=1, le=1000)
    supersedes_batch_id: UUID | None = None
    dataset: str
    method: str
    evaluation_set_sha256: str | None = Field(default=None, pattern=r'^[0-9a-f]{64}$')
    release_sha: str = Field(pattern=r'^[0-9a-f]{40}$')
    observed_at: datetime
    observed_precision: str = 'instant'
    selected_questions: StrictInt = Field(ge=1, le=1000)
    provenance: QualityProvenance
    cases: list[QualityCase] = Field(min_length=1, max_length=1000)

    @field_validator('observed_at')
    @classmethod
    def aware_time(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError('quality_observed_at_timezone_required')
        return value

    @model_validator(mode='after')
    def valid_batch(self):
        if self.observed_precision not in {'day','instant'}:
            raise ValueError('quality_observed_precision_invalid')
        if self.observed_precision == 'day' and (self.observed_at.utcoffset().total_seconds()!=0 or any((self.observed_at.hour,self.observed_at.minute,self.observed_at.second,self.observed_at.microsecond))):
            raise ValueError('quality_day_bucket_requires_midnight')
        if self.schema_version != SCHEMA_VERSION or self.rubric_version != RUBRIC_VERSION:
            raise ValueError('unsupported_quality_contract')
        if self.dataset not in {'qa', 'synthetic'}:
            raise ValueError('production_review_import_forbidden')
        if self.method not in {'independent_qa','human_review','synthetic_test'}:
            raise ValueError('quality_method_invalid')
        if self.dataset == 'synthetic' and self.method != 'synthetic_test':
            raise ValueError('synthetic_method_required')
        if self.dataset == 'qa' and self.method == 'synthetic_test':
            raise ValueError('qa_method_required')
        if len({c.case_key for c in self.cases}) != len(self.cases) or len(self.cases)!=self.selected_questions:
            raise ValueError('quality_case_count_invalid')
        if self.supersedes_batch_id == self.batch_id:
            raise ValueError('quality_batch_cannot_supersede_itself')
        if (self.revision == 1) != (self.supersedes_batch_id is None):
            raise ValueError('quality_revision_lineage_required')
        return self
