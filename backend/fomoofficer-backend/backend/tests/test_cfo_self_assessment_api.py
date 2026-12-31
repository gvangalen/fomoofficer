import asyncio,json
from unittest.mock import AsyncMock
import pytest,httpx
from fastapi import FastAPI,HTTPException
from sqlalchemy.exc import ProgrammingError
from backend.api.cfo_self_assessment_api import router
from backend.api.admin_api import get_current_user
from backend.infrastructure.database import get_db
from backend.services.cfo_self_assessment_service import CfoSelfAssessmentService,SelfAssessmentError
from backend.schemas.cfo_self_assessment_schema import STAGES

BASE='/api/admin/cfo-quality/self-assessment/cases'

def app_for(role='admin'):
 app=FastAPI();app.include_router(router,prefix='/api');called=[];database=AsyncMock()
 async def principal():
  if role is None:raise HTTPException(401)
  return {'id':19,'role':role}
 async def db():called.append(True);yield database
 app.dependency_overrides[get_current_user]=principal;app.dependency_overrides[get_db]=db
 return app,called,database

def send(app,method,path,**kwargs):
 async def work():
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as client:return await client.request(method,path,**kwargs)
 return asyncio.run(work())

@pytest.mark.parametrize('method,path',[('GET',BASE),('POST',BASE),('GET',BASE+'/missing'),('POST',BASE+'/missing/reviews'),('DELETE',BASE+'/missing')])
@pytest.mark.parametrize('role',[None,'user','support'])
def test_every_endpoint_requires_admin_before_self_storage(method,path,role):
 app,called,_=app_for(role);response=send(app,method,path,json={'PRIVATE_SECRET':'must not echo'})
 assert response.status_code==(401 if role is None else 403) and not called

@pytest.mark.parametrize('body',[{'source_run_id':'finn-v2-own-test','own_test_material_consent':False},
 {'source_run_id':'finn-v2-own-test','own_test_material_consent':True,'answer':'PRIVATE_SECRET_SENTINEL'},
 {'source_run_id':'finn-v2-own-test','own_test_material_consent':True,'owner_user_id':1}])
def test_invalid_designation_input_is_fixed_error_without_reflection(body):
 app,_,_=app_for();response=send(app,'POST',BASE,json=body)
 assert response.status_code==422 and response.json()=={'detail':{'code':'SELF_INPUT_INVALID'}}
 assert 'PRIVATE_SECRET' not in response.text

def test_body_bound_and_duplicate_keys_reject_without_service(monkeypatch):
 app,_,_=app_for();method=AsyncMock();monkeypatch.setattr(CfoSelfAssessmentService,'register',method)
 response=send(app,'POST',BASE,content=b'x'*65537);assert response.status_code==413
 response=send(app,'POST',BASE,content=b'{"source_run_id":"finn-v2-own-test","own_test_material_consent":true,"own_test_material_consent":true}')
 assert response.status_code==422;method.assert_not_awaited()

def test_route_always_derives_owner_from_authenticated_session(monkeypatch):
 app,_,_=app_for();method=AsyncMock(return_value={'case_id':'own-case'});monkeypatch.setattr(CfoSelfAssessmentService,'register',method)
 response=send(app,'POST',BASE,json={'source_run_id':'finn-v2-own-test','own_test_material_consent':True})
 assert response.status_code==200 and method.await_args.kwargs['owner_id']==19

def test_foreign404_does_not_reveal_source(monkeypatch):
 app,_,db=app_for();monkeypatch.setattr(CfoSelfAssessmentService,'detail',AsyncMock(side_effect=SelfAssessmentError('SELF_CASE_NOT_FOUND',404)))
 response=send(app,'GET',BASE+'/some-other-case');assert response.status_code==404 and response.json()=={'detail':{'code':'SELF_CASE_NOT_FOUND'}};db.rollback.assert_awaited_once()

def test_database_failures_never_reflect_notes_or_sql(monkeypatch):
 app,_,db=app_for();monkeypatch.setattr(CfoSelfAssessmentService,'list_cases',AsyncMock(side_effect=ProgrammingError('PRIVATE_SECRET_SQL',{},Exception('secret'))))
 response=send(app,'GET',BASE);assert response.status_code==503 and response.json()=={'detail':{'code':'SELF_UNAVAILABLE'}}
 assert 'secret' not in response.text and 'PRIVATE' not in response.text;db.rollback.assert_awaited_once()

def test_client_cannot_assert_publication_pass_or_spoof_reviewer(monkeypatch):
 app,_,_=app_for();method=AsyncMock();monkeypatch.setattr(CfoSelfAssessmentService,'save_review',method)
 for extra in ({},{'reviewer_user_id':1}):
  data={'expected_revision':0,'request_id':'b1cc77d2-e9d4-47b8-b530-4c0adc9b2381','source_fingerprint':'a'*64,
        'steps':{stage:{'status':'PASS' if stage=='presentation' else None,'note':''} for stage in STAGES},**extra}
  response=send(app,'POST',BASE+'/own-case/reviews',json=data);assert response.status_code==422
 method.assert_not_awaited()
