import asyncio,json
from unittest.mock import AsyncMock
import pytest,httpx
from fastapi import FastAPI,HTTPException
from sqlalchemy.exc import ProgrammingError
from backend.api.admin_cfo_quality_api import router
from backend.api.admin_api import get_current_user
from backend.infrastructure.database import get_db
from backend.services.admin_cfo_quality_service import AdminCfoQualityService,filters,serialize_technical_case,serialize_review_case


def run(coro):return asyncio.run(coro)

@pytest.mark.parametrize('path',['/api/admin/cfo-quality/overview','/api/admin/cfo-quality/cases','/api/admin/cfo-quality/cases/run:example'])
@pytest.mark.parametrize('role',[None,'user','support'])
def test_every_quality_endpoint_requires_admin_before_quality_query(path,role,monkeypatch):
 app=FastAPI();app.include_router(router,prefix='/api');called=[]
 async def principal():
  if role is None:raise HTTPException(status_code=401)
  return {'id':19,'role':role}
 async def db():
  called.append(True);yield AsyncMock()
 app.dependency_overrides[get_current_user]=principal;app.dependency_overrides[get_db]=db
 async def work():
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
   r=await c.get(path);assert r.status_code==(401 if role is None else 403)
 run(work());assert not called


def test_admin_response_not_backend_database_details(monkeypatch):
 app=FastAPI();app.include_router(router,prefix='/api');database=AsyncMock()
 async def principal():return {'id':19,'role':'admin'}
 async def db():yield database
 async def broken(self,**kwargs):raise ProgrammingError('PRIVATE_SQL_PASSWORD_SENTINEL',{},Exception('secret'))
 app.dependency_overrides[get_current_user]=principal;app.dependency_overrides[get_db]=db
 monkeypatch.setattr(AdminCfoQualityService,'overview',broken)
 async def work():
  async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app),base_url='http://test') as c:
   r=await c.get('/api/admin/cfo-quality/overview');assert r.status_code==503
   assert r.json()=={'detail':{'code':'CFO_QUALITY_UNAVAILABLE'}}
   assert 'PRIVATE_SQL' not in r.text and 'secret' not in r.text
 run(work());database.rollback.assert_awaited_once()

@pytest.mark.parametrize('kwargs',[{'days':0},{'days':91},{'days':True},{'release':'bad'},
 {'dataset':'production'},{'dataset':'all'},{'method':'arbitrary'},{'dataset':'runtime_technical','method':'independent_qa'}])
def test_bounded_filters(kwargs):
 with pytest.raises(ValueError):filters(**kwargs)


def test_technical_projection_ignores_private_payload_and_untrusted_labels():
 row={'id':'finn-v2-run-own','status':'PRIVATE_STATUS_SENTINEL','transport':'private-channel',
  'configured_model_id':'private\nkey','release_sha':'PRIVATE_RELEASE','message':'PRIVATE_PROMPT',
  'response_json':{'content':'PRIVATE_ANSWER'},'policy_json':{'private':True}}
 d=serialize_technical_case(row);s=json.dumps(d)
 assert all(v not in s for v in ['PRIVATE_STATUS','private-channel','PRIVATE_PROMPT','PRIVATE_ANSWER','PRIVATE_RELEASE','private\\nkey'])
 assert d['outcome']=='UNKNOWN' and all(x['status']=='UNKNOWN' for x in d['steps'])
 assert d['technical']['run_status']=='unknown' and d['technical']['actual_model_id'] is None


def test_case_outcome_flags_failure_even_if_prior_stage_unknown():
 from backend.services.cfo_quality_contract import case_outcome
 assert case_outcome([{'status':'UNKNOWN'},{'status':'FAIL'},{'status':'PASS'},{'status':'PASS'}])=='FAIL'

@pytest.mark.parametrize('stats',[{'batches':201,'cases':201,'bytes':1000},{'batches':1,'cases':5001,'bytes':1000},{'batches':1,'cases':1,'bytes':8*1024*1024+1}])
def test_review_budget_rejects_before_materializing_any_case(stats):
 from unittest.mock import MagicMock
 from backend.services.admin_cfo_quality_service import QualityUnavailable
 result=MagicMock();result.mappings.return_value.one.return_value=stats
 db=AsyncMock();db.execute.return_value=result
 service=AdminCfoQualityService(db)
 with pytest.raises(QualityUnavailable):run(service._review_batches(filters(dataset='qa')))
 assert db.execute.await_count==1
 sql=str(db.execute.await_args.args[0])
 assert 'SUM(jsonb_array_length' in sql and 'SELECT batch_id' not in sql
