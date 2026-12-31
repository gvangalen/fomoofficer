"""Owner-designated self review; separate from published QA and runtime scores."""
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, StrictBool, constr, field_validator

STAGES = ('understanding', 'sources', 'coaching', 'presentation')
Outcome = Literal['PASS', 'FAIL', 'UNKNOWN', 'NOT_APPLICABLE']

class Closed(BaseModel):
    model_config = ConfigDict(extra='forbid')

class RegisterCase(Closed):
    source_run_id: constr(strict=True, min_length=8, max_length=128, pattern=r'^[A-Za-z0-9_-]+$')
    own_test_material_consent: StrictBool
    expected_result: constr(strict=True, max_length=4000) | None = None

    @field_validator('own_test_material_consent')
    @classmethod
    def explicit_consent(cls, value):
        if value is not True: raise ValueError('explicit_own_test_consent_required')
        return value

    @field_validator('expected_result')
    @classmethod
    def no_nul(cls, value):
        if value is not None and '\x00' in value: raise ValueError('invalid_text')
        return value

class Step(Closed):
    status: Outcome | None = None
    note: constr(strict=True, max_length=2000) = ''

    @field_validator('note')
    @classmethod
    def no_nul(cls, value):
        if '\x00' in value: raise ValueError('invalid_text')
        return value

class Steps(Closed):
    understanding: Step
    sources: Step
    coaching: Step
    presentation: Step

class SaveReview(Closed):
    expected_revision: int
    request_id: UUID
    source_fingerprint: constr(strict=True, pattern=r'^[0-9a-f]{64}$')
    steps: Steps

    @field_validator('expected_revision', mode='before')
    @classmethod
    def revision(cls, value):
        if type(value) is not int or not 0 <= value <= 100: raise ValueError('invalid_revision')
        return value

    @field_validator('steps')
    @classmethod
    def no_unproven_publication(cls, value):
        if value.presentation.status not in (None, 'UNKNOWN'):
            raise ValueError('publication_evidence_unavailable')
        return value
