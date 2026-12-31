import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock
from uuid import uuid4
import pytest
from pydantic import ValidationError
from backend.schemas.cfo_self_assessment_schema import RegisterCase, SaveReview, STAGES
from backend.services.cfo_self_assessment_service import CfoSelfAssessmentService, SelfAssessmentError, empty_steps, expire_self_assessments, sha, canonical

NOW=datetime.now(timezone.utc)

def source(**changes):
 row={'id':'finn-v2-own-test','user_id':1,'status':'completed','visibility':'visible','interaction_mode':'READ',
 'created_at':NOW-timedelta(hours=1),'completed_at':NOW-timedelta(minutes=2),'question':'  Mijn eigen testvraag?\n',
 'answer_type':'string','projection_type':None,'projection_answer_type':None,'answer':'Volledig antwoord.\nTweede regel <b>blijft tekst</b>.  ', 'response_mode':'READ','proposal_id':None,
 'confirmation_required':'false','confirmation_type':'boolean','projection_proposal_id':None,'projection_confirmation':None,'projection_confirmation_type':None,'intake_release_sha':'a'*40,'configured_model_id':'gpt-6-luna','contract_owner':1,
 'projection_answer':None,'projection_mode':None,'projection_bytes':None}
 row.update(changes);row.setdefault('question_bytes',len(row['question'].encode()) if row['question'] else 0);row.setdefault('answer_bytes',len(row['answer'].encode()) if row['answer'] else 0)
 return row

class Result:
 def __init__(self,row=None,rows=None,count=None,rowcount=1):self.row=row;self.rows=rows or [];self.count=count;self.rowcount=rowcount
 def mappings(self):return self
 def one_or_none(self):return self.row
 def all(self):return self.rows
 def scalar_one(self):return self.count
 def scalar_one_or_none(self):return self.count
class DB:
 def __init__(self,*results):self.results=list(results);self.calls=[];self.commit=AsyncMock();self.rollback=AsyncMock()
 async def execute(self,query,params=None):
  self.calls.append((str(query),params));return self.results.pop(0) if self.results else Result()


def payload(**changes):
 value={'expected_revision':0,'request_id':str(uuid4()),'source_fingerprint':'a'*64,'steps':empty_steps()};value.update(changes)
 return SaveReview.model_validate(value)

@pytest.mark.parametrize('bad',[False,1,'true',None])
def test_consent_is_literal_own_test_optin_not_truthy(bad):
 with pytest.raises(ValidationError):RegisterCase.model_validate({'source_run_id':'finn-v2-own-test','own_test_material_consent':bad})

@pytest.mark.parametrize('field',['answer','question','owner_user_id','reviewer_user_id','model','created_at'])
def test_designation_cannot_upload_or_spoof_cfo_text_or_owner(field):
 with pytest.raises(ValidationError):RegisterCase.model_validate({'source_run_id':'finn-v2-own-test','own_test_material_consent':True,field:'PRIVATE_SENTINEL'})

@pytest.mark.parametrize('status',['PASS','FAIL','NOT_APPLICABLE'])
def test_publication_requires_evidence_never_inferred_from_completed_server_run(status):
 steps=empty_steps();steps['presentation']['status']=status
 with pytest.raises(ValidationError):payload(steps=steps)

def test_unreviewed_is_null_and_distinct_from_reviewed_unknown():
 steps=empty_steps();steps['sources']['status']='UNKNOWN';model=payload(steps=steps)
 assert model.steps.understanding.status is None and model.steps.sources.status=='UNKNOWN'
 assert payload().steps.presentation.status is None

@pytest.mark.parametrize('bad',[True,-1,101,'1'])
def test_revision_is_strict_and_bounded(bad):
 with pytest.raises(ValidationError):payload(expected_revision=bad)

@pytest.mark.parametrize('kind',['note','expected'])
def test_text_bounds_reject_not_truncate(kind):
 if kind=='note':
  steps=empty_steps();steps['coaching']['note']='x'*2001
  with pytest.raises(ValidationError):payload(steps=steps)
 else:
  with pytest.raises(ValidationError):RegisterCase.model_validate({'source_run_id':'finn-v2-own-test','own_test_material_consent':True,'expected_result':'x'*4001})

def test_exact_literal_source_snapshot_and_owner_bound_scalar_query():
 db=DB(Result(row=source()));service=CfoSelfAssessmentService(db)
 row,fingerprint,expires=asyncio.run(service._source(run_id='finn-v2-own-test',owner_id=1))
 assert row['question']==source()['question'] and row['answer']==source()['answer']
 assert len(fingerprint)==64 and expires==source()['created_at']+timedelta(days=30)
 sql,params=db.calls[0];assert 'r.user_id=:uid' in sql and params=={'run':'finn-v2-own-test','uid':1}
 assert 'state_json' not in sql and 'SELECT r.*' not in sql and 'SELECT *' not in sql

@pytest.mark.parametrize('change,code',[({'status':'queued'},'INELIGIBLE'),({'visibility':'shadow'},'INELIGIBLE'),
 ({'interaction_mode':'EVALUATE'},'INELIGIBLE'),({'response_mode':'CREATE_PROPOSAL'},'INELIGIBLE'),
 ({'answer_type':'object'},'INELIGIBLE'),({'answer_type':'number'},'INELIGIBLE'),({'projection_type':'object','projection_answer_type':'object'},'INELIGIBLE'),({'contract_owner':2},'INELIGIBLE'),({'proposal_id':'proposal-id'},'INELIGIBLE'),({'confirmation_required':'true'},'INELIGIBLE'),({'confirmation_required':'false','confirmation_type':'string'},'INELIGIBLE'),({'projection_confirmation':'false','projection_confirmation_type':'string'},'INELIGIBLE'),
 ({'question':'[redacted by finn_v2_retention]'},'TEXT_UNAVAILABLE'),({'question':''},'TEXT_UNAVAILABLE'),
 ({'answer':''},'TEXT_UNAVAILABLE'),({'question_bytes':32769},'TOO_LARGE'),({'answer_bytes':131073},'TOO_LARGE'),
 ({'projection_bytes':131073},'TOO_LARGE'),({'projection_answer':'ander serverantwoord'},'ANSWER_MISMATCH'),
 ({'projection_mode':'EVALUATE'},'ANSWER_MISMATCH'),({'created_at':NOW-timedelta(days=31)},'EXPIRED')])
def test_source_admission_closed_and_no_fabricated_answer(change,code):
 db=DB(Result(row=source(**change)))
 with pytest.raises(SelfAssessmentError,match=code):asyncio.run(CfoSelfAssessmentService(db)._source(run_id='finn-v2-own-test',owner_id=1))
 db.commit.assert_not_awaited()

def test_missing_foreign_source_returns_same404_without_body():
 db=DB(Result(row=None))
 with pytest.raises(SelfAssessmentError) as error:asyncio.run(CfoSelfAssessmentService(db)._source(run_id='foreign-run',owner_id=1))
 assert error.value.status==404

@pytest.mark.parametrize('case_id',[str(uuid4()),'malformed-secret-id'])
def test_foreign_or_missing_case_is404_before_source_lookup(case_id):
 db=DB(Result(row=None))
 with pytest.raises(SelfAssessmentError) as error:asyncio.run(CfoSelfAssessmentService(db).detail(case_id=case_id,owner_id=1))
 assert error.value.status==404
 if db.calls:assert db.calls[0][1]['uid']==1 and len(db.calls)==1

def test_stale_review_cas_does_not_insert_or_commit(monkeypatch):
 db=DB(Result(count=1),Result(count=None));service=CfoSelfAssessmentService(db);service._case=AsyncMock(return_value={'id':uuid4(),'revision':2,'source_fingerprint':'a'*64})
 with pytest.raises(SelfAssessmentError,match='REVISION_CONFLICT'):asyncio.run(service.save_review(case_id=str(uuid4()),owner_id=1,payload=payload()))
 assert len(db.calls)==2 and 'SELECT request_sha256' in db.calls[1][0];db.commit.assert_not_awaited()

def test_idempotent_request_replay_cannot_append_even_after_later_revision():
 request=payload();digest=sha(canonical(request.model_dump(mode='json',exclude={'request_id'})))
 db=DB(Result(count=1),Result(count=digest));service=CfoSelfAssessmentService(db);case_id=uuid4();service._case=AsyncMock(return_value={'id':case_id,'revision':3,'source_fingerprint':'a'*64});service.detail=AsyncMock(return_value={'revision':3})
 assert asyncio.run(service.save_review(case_id=case_id,owner_id=1,payload=request))=={'revision':3}
 assert len(db.calls)==2;db.commit.assert_not_awaited()

def test_save_appends_own_server_reviewer_and_preserves_partial_unknown():
 db=DB(Result(count=1),Result(count=None),Result(),Result());service=CfoSelfAssessmentService(db);case_id=uuid4();service._case=AsyncMock(return_value={'id':case_id,'revision':0,'source_fingerprint':'a'*64});service.detail=AsyncMock(return_value={'revision':1})
 steps=empty_steps();steps['sources']={'status':'UNKNOWN','note':'eigen toelichting'}
 assert asyncio.run(service.save_review(case_id=case_id,owner_id=1,payload=payload(steps=steps)))=={'revision':1}
 sql,params=db.calls[2];assert 'INSERT INTO cfo_self_assessment_reviews' in sql and params['uid']==1 and params['revision']==1
 assert '"understanding":null' in params['grades'] and '"sources":"UNKNOWN"' in params['grades'];db.commit.assert_awaited_once()

def test_retention_erases_all_old_revision_notes_without_leaf_exception():
 db=DB(Result(rowcount=1),Result(rowcount=4),Result(rowcount=0))
 result=asyncio.run(expire_self_assessments(db,message_days=30))
 assert result=={'cases_erased':1,'review_notes_erased':4,'tombstones_deleted':0}
 assert "SET notes_json='{}'" in db.calls[1][0] and 'revision' not in db.calls[1][0]
 assert 'candidate' not in ''.join(sql for sql,_ in db.calls) and 'UPDATE finn_v2_runs' not in ''.join(sql for sql,_ in db.calls)
