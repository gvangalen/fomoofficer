"""Actual storage/CAS/retention proof on explicitly authorized own57761schemas."""
import asyncio
from datetime import datetime, timedelta, timezone
import importlib.util
import json
import os
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4
import psycopg2
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from backend.schemas.cfo_self_assessment_schema import RegisterCase, SaveReview, STAGES
from backend.services.cfo_self_assessment_service import CfoSelfAssessmentService, SelfAssessmentError, empty_steps, expire_self_assessments
import backend.services.cfo_self_assessment_service as service_module

class Lab:
 def __repr__(self):return '<OwnSelfAssessmentPostgresLab>'
 def engine(self):return create_async_engine(self._dsn.replace('postgresql://','postgresql+asyncpg://',1), pool_size=4,max_overflow=0,connect_args={'server_settings':{'search_path':self.schema}})
 def source(self,run='finn-v2-own-test',owner=1,question='  Eigen testvraag?\n',answer='Volledig antwoord.\nTweede regel <b>alleen tekst</b>. ',created=None,**change):
  created=created or datetime.now(timezone.utc)-timedelta(hours=1)
  body={'mode':'READ','content':answer,'proposal_id':None,'confirmation_required':False};body.update(change.pop('response',{}))
  values={'status':'completed','visibility':'visible','interaction_mode':'READ'};values.update(change)
  with self.control.cursor() as c:
   c.execute('''INSERT INTO finn_v2_runs(id,user_id,message,response_json,created_at,completed_at,status,visibility,interaction_mode,quality_metadata_json)
 VALUES(%s,%s,%s,%s::jsonb,%s,%s,%s,%s,%s,%s::jsonb)''',(run,owner,question,json.dumps(body),created,created+timedelta(minutes=1),values['status'],values['visibility'],values['interaction_mode'],json.dumps({'schema_version':'cfo_quality_intake.v1','intake_release_sha':'a'*40,'configured_model_id':'gpt-6-luna'})))
  return run

@pytest.fixture
def pg(monkeypatch,request):
 raw=os.getenv('CFO_SELF_ASSESSMENT_TEST_DATABASE_URL','')
 if not raw:pytest.skip('explicit own self-assessment57761PostgreSQL lab required')
 url=urlparse(raw.replace('postgresql+asyncpg://','postgresql://'))
 if (url.hostname,url.port,url.path)!=('127.0.0.1',57761,'/cfo_self_assessment_test'):raise RuntimeError('self_assessment_pg_guard_rejected')
 lab=Lab();lab._dsn=raw;lab.schema='self_assessment_test_'+uuid4().hex;lab.control=psycopg2.connect(raw.replace('postgresql+asyncpg://','postgresql://'));lab.control.autocommit=True
 monkeypatch.setenv('FINN_V2_MESSAGE_RETENTION_DAYS','30')
 with lab.control.cursor() as c:
  c.execute(f'CREATE SCHEMA {lab.schema}');c.execute(f'SET search_path TO {lab.schema}')
  c.execute('''CREATE TABLE users(id integer PRIMARY KEY,role text NOT NULL);
 INSERT INTO users VALUES(1,'admin'),(2,'admin'),(3,'user');
 CREATE TABLE finn_v2_runs(id varchar PRIMARY KEY,user_id integer REFERENCES users(id) ON DELETE CASCADE,
 message text,response_json jsonb,created_at timestamptz NOT NULL,completed_at timestamptz,status text,visibility text,interaction_mode text,quality_metadata_json jsonb);
 CREATE TABLE finn_v2_runtime_contracts(run_id varchar PRIMARY KEY REFERENCES finn_v2_runs(id) ON DELETE CASCADE,user_id integer,terminal_projection_json jsonb);
 CREATE TABLE cfo_quality_review_batches(sentinel integer NOT NULL); INSERT INTO cfo_quality_review_batches VALUES(42);''')
  path=Path(__file__).parents[1]/'scripts/migrations/2026_12_31_finn_v2_self_assessment.py';spec=importlib.util.spec_from_file_location('self_assessment_migration_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);lab.migration=m.SQL
  if getattr(request,'param',None)=='orm_baseline':
   from sqlalchemy import create_engine
   from backend.infrastructure.database import Base
   from backend.infrastructure import models
   engine=create_engine(raw.replace('postgresql+asyncpg://','postgresql://'),connect_args={'options':'-c search_path='+lab.schema})
   try:Base.metadata.create_all(engine,tables=[models.CfoSelfAssessmentCase.__table__,models.CfoSelfAssessmentReview.__table__])
   finally:engine.dispose()
   # These checks execute BEFORE versioned SQL/triggers, so create_all cannot
   # silently leave weaker checks behind CREATE TABLE IF NOT EXISTS.
   run=lab.source('finn-v2-orm-precheck');case=str(uuid4())
   c.execute('BEGIN')
   try:
    c.execute('''INSERT INTO cfo_self_assessment_cases(id,owner_user_id,source_run_id,consent_version,consented_at,
 source_fingerprint,question_sha256,answer_sha256,source_created_at,source_completed_at,question_snapshot,answer_snapshot,expires_at)
 VALUES(%s,1,%s,'own_test_material.v1',NOW(),%s,%s,%s,NOW(),NOW(),'own test','own answer',NOW()+INTERVAL '30 days')''',(case,run,'a'*64,'b'*64,'c'*64))
    c.execute('SAVEPOINT negative_check')
    with pytest.raises(psycopg2.errors.CheckViolation):c.execute('UPDATE cfo_self_assessment_cases SET question_snapshot=%s WHERE id=%s',('x'*32769,case))
    c.execute('ROLLBACK TO SAVEPOINT negative_check')
    grades={stage:None for stage in STAGES};grades['presentation']='PASS';notes={stage:'' for stage in STAGES}
    with pytest.raises(psycopg2.errors.CheckViolation):c.execute('''INSERT INTO cfo_self_assessment_reviews(id,case_id,reviewer_user_id,revision,request_id,request_sha256,source_fingerprint,statuses_json,notes_json)
 VALUES(%s,%s,1,1,%s,%s,%s,%s::jsonb,%s::jsonb)''',(str(uuid4()),case,str(uuid4()),'d'*64,'a'*64,json.dumps(grades),json.dumps(notes)))
    c.execute('ROLLBACK TO SAVEPOINT negative_check')
    grades['presentation']='UNKNOWN';notes['coaching']='x'*2001
    with pytest.raises(psycopg2.errors.CheckViolation):c.execute('''INSERT INTO cfo_self_assessment_reviews(id,case_id,reviewer_user_id,revision,request_id,request_sha256,source_fingerprint,statuses_json,notes_json)
 VALUES(%s,%s,1,1,%s,%s,%s,%s::jsonb,%s::jsonb)''',(str(uuid4()),case,str(uuid4()),'d'*64,'a'*64,json.dumps(grades),json.dumps(notes)))
    c.execute('ROLLBACK TO SAVEPOINT negative_check');lab.orm_checks_verified=True
   finally:c.execute('ROLLBACK')
  c.execute(m.SQL)
 try:yield lab
 finally:
  with lab.control.cursor() as c:c.execute('SET search_path TO public');c.execute(f'DROP SCHEMA {lab.schema} CASCADE')
  lab.control.close()

async def with_service(lab,work):
 engine=lab.engine()
 try:
  factory=async_sessionmaker(engine,expire_on_commit=False)
  async with factory() as db:return await work(CfoSelfAssessmentService(db),db)
 finally:await engine.dispose()

def register(run,expected='Eigen verwacht resultaat'):
 return RegisterCase(source_run_id=run,own_test_material_consent=True,expected_result=expected)

def review(case,revision=0,request=None,status='PASS',note='Eigen toelichting'):
 steps=empty_steps();steps['understanding']={'status':status,'note':note};steps['sources']={'status':'UNKNOWN','note':''};steps['presentation']={'status':'UNKNOWN','note':'Oorspronkelijk/deliverybewijs ontbreekt'}
 return SaveReview(expected_revision=revision,request_id=request or uuid4(),source_fingerprint=case['source_fingerprint'],steps=steps)

def test_additive_migration_replay_never_changes_existing_source_or_qa(pg):
 run=pg.source()
 with pg.control.cursor() as c:
  c.execute('SELECT xmin::text FROM finn_v2_runs WHERE id=%s',(run,));before=c.fetchone()[0]
  c.execute(pg.migration);c.execute(pg.migration)
  c.execute('SELECT xmin::text FROM finn_v2_runs WHERE id=%s',(run,));assert c.fetchone()[0]==before
  c.execute('SELECT sentinel FROM cfo_quality_review_batches');assert c.fetchone()[0]==42

def test_full_literal_case_save_reopen_revision_replay_and_newrun_empty(pg):
 first=pg.source();second=pg.source('finn-v2-second-own-test')
 async def work(service,db):
  case=await service.register(owner_id=1,payload=register(first));assert case['revision']==0 and case['review']['steps']==empty_steps()
  assert case['question']=='  Eigen testvraag?\n' and case['answer']=='Volledig antwoord.\nTweede regel <b>alleen tekst</b>. '
  assert case['source']['actual_model_id'] is None and case['publication_evidence']=='UNAVAILABLE'
  request=review(case);saved=await service.save_review(case_id=case['case_id'],owner_id=1,payload=request)
  assert saved['revision']==1 and saved['review']['reviewer_user_id']==1 and saved['review']['reviewed_at'] is not None
  assert saved['review']['steps']['coaching']['status'] is None and saved['review']['steps']['sources']['status']=='UNKNOWN'
  replay=await service.save_review(case_id=case['case_id'],owner_id=1,payload=request);assert replay['revision']==1 and len(replay['history'])==1
  later=await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case,revision=1,note='Gewijzigd eigen oordeel'))
  assert [h['revision'] for h in later['history']]==[1,2] and later['history'][0]['steps']['understanding']['note']=='Eigen toelichting'
  again=await service.register(owner_id=1,payload=register(first));assert again['case_id']==case['case_id'] and again['revision']==2
  new=await service.register(owner_id=1,payload=register(second));assert new['revision']==0 and new['review']['steps']==empty_steps() and new['source_fingerprint']!=case['source_fingerprint']
  listing=await service.list_cases(owner_id=1);assert listing['total']==2
  assert all(not {'question','answer','expected_result','note'} & item.keys() for item in listing['items'])
  return str(case['case_id'])
 case_id=asyncio.run(with_service(pg,work))
 async def reopen(service,db):
  case=await service.detail(case_id=case_id,owner_id=1);assert case['revision']==2 and case['expected_result']=='Eigen verwacht resultaat'
 asyncio.run(with_service(pg,reopen))
 with pg.control.cursor() as c:c.execute('SELECT sentinel FROM cfo_quality_review_batches');assert c.fetchone()[0]==42

def test_crossowner_source_case_review_withdraw_and_listing_are_isolated(pg):
 run=pg.source()
 async def work(service,db):
  case=await service.register(owner_id=1,payload=register(run))
  for method,kwargs in [('register',{'payload':register(run)}),('detail',{'case_id':case['case_id']}),('save_review',{'case_id':case['case_id'],'payload':review(case)}),('withdraw',{'case_id':case['case_id']})]:
   with pytest.raises(SelfAssessmentError) as error:await getattr(service,method)(owner_id=2,**kwargs)
   assert error.value.status==404
   await db.rollback()
  listing=await service.list_cases(owner_id=2);assert listing['items']==[] and listing['total']==0
 asyncio.run(with_service(pg,work))

def test_concurrent_compare_and_swap_has_one_winner_one409(pg):
 run=pg.source()
 async def scenario():
  async def setup(service,db):return await service.register(owner_id=1,payload=register(run))
  case=await with_service(pg,setup)
  engine=pg.engine();factory=async_sessionmaker(engine,expire_on_commit=False)
  async def contender(label):
   async with factory() as db:
    try:
     result=await CfoSelfAssessmentService(db).save_review(case_id=case['case_id'],owner_id=1,payload=review(case,note=label));return result['revision']
    except SelfAssessmentError as exc:
     await db.rollback();return exc.status
  try:results=await asyncio.wait_for(asyncio.gather(contender('eerste'),contender('tweede')),timeout=10)
  finally:await engine.dispose()
  assert sorted(results)==[1,409]
 asyncio.run(scenario())
 with pg.control.cursor() as c:c.execute('SELECT count(*) FROM cfo_self_assessment_reviews');assert c.fetchone()[0]==1

def test_redacted_source_never_resurrected_from_retained_response_and_erases_every_note(pg):
 run=pg.source()
 async def scenario():
  async def setup(service,db):
   case=await service.register(owner_id=1,payload=register(run))
   for revision in range(3):await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case,revision=revision,note='privé eigen notitie '+str(revision)))
   return case
  case=await with_service(pg,setup)
  with pg.control.cursor() as c:c.execute("UPDATE finn_v2_runs SET message='[redacted by finn_v2_retention]' WHERE id=%s",(run,))
  with pg.control.cursor() as c:
   c.execute('SELECT question_snapshot,answer_snapshot,expected_result FROM cfo_self_assessment_cases');assert c.fetchone()==(None,None,None)
   c.execute("SELECT count(*) FROM cfo_self_assessment_reviews WHERE notes_json<>'{}'::jsonb");assert c.fetchone()[0]==0
  async def check(service,db):
   with pytest.raises(SelfAssessmentError) as error:await service.detail(case_id=case['case_id'],owner_id=1)
   assert error.value.status==410;await db.rollback()
   assert (await service.list_cases(owner_id=1))['total']==0
   with pytest.raises(SelfAssessmentError):await service.register(owner_id=1,payload=register(run))
   await db.rollback();result=await expire_self_assessments(db,message_days=30);await db.commit();assert result['cases_erased']==0 and result['review_notes_erased']==0
  await with_service(pg,check)
 asyncio.run(scenario())
 with pg.control.cursor() as c:
  c.execute('SELECT question_snapshot,answer_snapshot,expected_result FROM cfo_self_assessment_cases');assert c.fetchone()==(None,None,None)
  c.execute("SELECT bool_and(notes_json='{}'::jsonb),count(*) FROM cfo_self_assessment_reviews");assert c.fetchone()==(True,3)
  c.execute("SELECT response_json->>'content' FROM finn_v2_runs WHERE id=%s",(run,));assert c.fetchone()[0].startswith('Volledig antwoord.')

def test_deadline_is_original_run_based_and_saving_never_renews_it(pg,monkeypatch):
 created=datetime.now(timezone.utc)-timedelta(days=29);run=pg.source(created=created)
 async def setup(service,db):
  case=await service.register(owner_id=1,payload=register(run));saved=await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case))
  assert saved['expires_at']==case['expires_at']==created+timedelta(days=30);return case
 case=asyncio.run(with_service(pg,setup));future=datetime.now(timezone.utc)+timedelta(days=2);monkeypatch.setattr(service_module,'now_utc',lambda:future)
 async def expire(service,db):
  with pytest.raises(SelfAssessmentError) as error:await service.detail(case_id=case['case_id'],owner_id=1)
  assert error.value.status==410;await db.rollback()
  result=await expire_self_assessments(db,message_days=30);await db.commit();assert result['cases_erased']==1 and result['review_notes_erased']==1
 asyncio.run(with_service(pg,expire))

def test_withdraw_erases_all_revisions_is_idempotent_and_blocks_reregistration(pg):
 run=pg.source()
 async def scenario(service,db):
  case=await service.register(owner_id=1,payload=register(run));await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case))
  assert await service.withdraw(case_id=case['case_id'],owner_id=1)=={'withdrawn':True}
  assert await service.withdraw(case_id=case['case_id'],owner_id=1)=={'withdrawn':True}
  with pytest.raises(SelfAssessmentError,match='WITHDRAWN'):await service.register(owner_id=1,payload=register(run))
 asyncio.run(with_service(pg,scenario))
 with pg.control.cursor() as c:
  c.execute('SELECT question_snapshot,answer_snapshot,expected_result FROM cfo_self_assessment_cases');assert c.fetchone()==(None,None,None)
  c.execute('SELECT notes_json FROM cfo_self_assessment_reviews');assert c.fetchone()[0]=={}

@pytest.mark.parametrize('delete', ['run','owner'])
def test_source_or_owner_delete_cascades_text_and_audit_rows(pg,delete):
 run=pg.source()
 async def scenario(service,db):
  case=await service.register(owner_id=1,payload=register(run));await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case))
 asyncio.run(with_service(pg,scenario))
 with pg.control.cursor() as c:
  if delete=='run':c.execute('DELETE FROM finn_v2_runs WHERE id=%s',(run,))
  else:c.execute('DELETE FROM users WHERE id=1')
  c.execute('SELECT count(*) FROM cfo_self_assessment_cases');assert c.fetchone()[0]==0
  c.execute('SELECT count(*) FROM cfo_self_assessment_reviews');assert c.fetchone()[0]==0

def test_changed_source_and_changed_projection_never_rebind_saved_grades(pg):
 run=pg.source()
 async def setup(service,db):return await service.register(owner_id=1,payload=register(run))
 case=asyncio.run(with_service(pg,setup))
 with pg.control.cursor() as c:c.execute("UPDATE finn_v2_runs SET response_json=jsonb_set(response_json,'{content}',to_jsonb('andere versie'::text)) WHERE id=%s",(run,))
 async def mismatch(service,db):
  with pytest.raises(SelfAssessmentError,match='CASE_EXPIRED'):await service.detail(case_id=case['case_id'],owner_id=1)
 asyncio.run(with_service(pg,mismatch))
 other=pg.source('finn-v2-projection-test')
 with pg.control.cursor() as c:c.execute('INSERT INTO finn_v2_runtime_contracts VALUES(%s,1,%s::jsonb)',(other,json.dumps({'response':{'content':'afwijkend serverantwoord','mode':'READ'}})))
 async def projected(service,db):
  with pytest.raises(SelfAssessmentError,match='ANSWER_MISMATCH'):await service.register(owner_id=1,payload=register(other))
 asyncio.run(with_service(pg,projected))

def test_database_rejects_rewriting_snapshot_review_or_fake_publication(pg):
 run=pg.source()
 async def setup(service,db):
  case=await service.register(owner_id=1,payload=register(run));await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case))
 asyncio.run(with_service(pg,setup))
 for sql in ("UPDATE cfo_self_assessment_cases SET answer_snapshot='vervangen'", "UPDATE cfo_self_assessment_reviews SET statuses_json=jsonb_set(statuses_json,'{presentation}','\"PASS\"')", "UPDATE cfo_self_assessment_reviews SET notes_json='{}'", 'DELETE FROM cfo_self_assessment_reviews'):
  with pg.control.cursor() as c:
   with pytest.raises(psycopg2.Error):c.execute(sql)

def test_history_revision_cap_is_closed_and_old_notes_remain_until_expiry(pg):
 run=pg.source()
 async def scenario(service,db):
  case=await service.register(owner_id=1,payload=register(run))
  for revision in range(100):await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case,revision=revision,note='versie '+str(revision)))
  saved=await service.detail(case_id=case['case_id'],owner_id=1);assert saved['revision']==100 and len(saved['history'])==100
  assert saved['history'][0]['steps']['understanding']['note']=='versie 0'
  with pytest.raises(SelfAssessmentError,match='REVISION_LIMIT'):await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case,revision=100))
 asyncio.run(with_service(pg,scenario))


def test_fifty_active_own_case_budget_and_withdrawal_never_resurrect_old_source(pg):
 runs=[pg.source('finn-v2-budget-'+str(n)) for n in range(51)]
 async def scenario(service,db):
  first=None
  for run in runs[:50]:
   saved=await service.register(owner_id=1,payload=register(run))
   if first is None:first=saved
  with pytest.raises(SelfAssessmentError,match='CASE_LIMIT'):await service.register(owner_id=1,payload=register(runs[50]))
  await db.rollback()
  await service.withdraw(case_id=first['case_id'],owner_id=1)
  fresh=await service.register(owner_id=1,payload=register(runs[50]));assert fresh['revision']==0
  with pytest.raises(SelfAssessmentError,match='WITHDRAWN'):await service.register(owner_id=1,payload=register(runs[0]))
  await db.rollback();assert (await service.list_cases(owner_id=1,limit=50))['total']==50
 asyncio.run(with_service(pg,scenario))


def test_concurrent_same_request_id_replays_one_immutable_review(pg):
 run=pg.source()
 async def scenario():
  async def setup(service,db):return await service.register(owner_id=1,payload=register(run))
  case=await with_service(pg,setup);request=review(case);engine=pg.engine();factory=async_sessionmaker(engine,expire_on_commit=False)
  async def submit():
   async with factory() as db:return await CfoSelfAssessmentService(db).save_review(case_id=case['case_id'],owner_id=1,payload=request)
  try:results=await asyncio.wait_for(asyncio.gather(submit(),submit()),timeout=10)
  finally:await engine.dispose()
  assert all(r['revision']==1 and len(r['history'])==1 for r in results)
 asyncio.run(scenario())
 with pg.control.cursor() as c:c.execute('SELECT count(*) FROM cfo_self_assessment_reviews');assert c.fetchone()[0]==1


@pytest.mark.parametrize('bad',[{'not':'a string'},12,True,[],None])
def test_source_json_content_cannot_be_coerced_to_a_fake_server_answer(pg,bad):
 run=pg.source(response={'content':bad})
 async def scenario(service,db):
  with pytest.raises(SelfAssessmentError,match='INELIGIBLE'):await service.register(owner_id=1,payload=register(run))
 asyncio.run(with_service(pg,scenario))
 with pg.control.cursor() as c:c.execute('SELECT count(*) FROM cfo_self_assessment_cases');assert c.fetchone()[0]==0


@pytest.mark.parametrize('change',[{'mode':'EVALUATE'},{'proposal_id':'some-proposal'},{'confirmation_required':True},{'confirmation_required':'false'},{'content':{'not':'a string'}}])
def test_old_writer_change_of_any_answer_admission_field_erases_existing_copy(pg,change):
 run=pg.source()
 async def setup(service,db):
  case=await service.register(owner_id=1,payload=register(run));await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case));return case
 case=asyncio.run(with_service(pg,setup))
 with pg.control.cursor() as c:
  c.execute('UPDATE finn_v2_runs SET response_json=response_json||%s::jsonb WHERE id=%s',(json.dumps(change),run))
  c.execute('SELECT question_snapshot,answer_snapshot,expected_result FROM cfo_self_assessment_cases');assert c.fetchone()==(None,None,None)
  c.execute('SELECT notes_json FROM cfo_self_assessment_reviews');assert c.fetchone()[0]=={}
 async def unavailable(service,db):
  with pytest.raises(SelfAssessmentError) as error:await service.detail(case_id=case['case_id'],owner_id=1)
  assert error.value.status==410
 asyncio.run(with_service(pg,unavailable))


def test_projection_content_type_and_change_are_also_fail_closed_and_erase_copy(pg):
 run=pg.source()
 with pg.control.cursor() as c:
  c.execute('INSERT INTO finn_v2_runtime_contracts VALUES(%s,1,%s::jsonb)',(run,json.dumps({'response':{'content':'Volledig antwoord.\nTweede regel <b>alleen tekst</b>. ','mode':'READ'}})))
 async def setup(service,db):return await service.register(owner_id=1,payload=register(run))
 case=asyncio.run(with_service(pg,setup))
 with pg.control.cursor() as c:
  c.execute('UPDATE finn_v2_runtime_contracts SET terminal_projection_json=%s::jsonb WHERE run_id=%s',(json.dumps({'response':{'content':{'fake':'answer'},'mode':'READ'}}),run))
  c.execute('SELECT question_snapshot,answer_snapshot FROM cfo_self_assessment_cases');assert c.fetchone()==(None,None)
 async def unavailable(service,db):
  with pytest.raises(SelfAssessmentError) as error:await service.detail(case_id=case['case_id'],owner_id=1)
  assert error.value.status==410
 asyncio.run(with_service(pg,unavailable))


def test_review_and_direct_source_redaction_have_consistent_locks_and_no_deadlock(pg):
 from sqlalchemy import text
 run=pg.source()
 async def scenario():
  async def setup(service,db):return await service.register(owner_id=1,payload=register(run))
  case=await with_service(pg,setup);engine=pg.engine();factory=async_sessionmaker(engine,expire_on_commit=False)
  before_source=asyncio.Event();source_locked=asyncio.Event();continue_source=asyncio.Event()
  async def save():
   async with factory() as db:
    service=CfoSelfAssessmentService(db);original=service._source
    async def paused(**kwargs):before_source.set();await continue_source.wait();return await original(**kwargs)
    service._source=paused
    try:await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case));return 'saved'
    except SelfAssessmentError as exc:await db.rollback();return exc.status
  async def redact():
   await before_source.wait()
   async with factory() as db:
    await db.execute(text('SELECT id FROM finn_v2_runs WHERE id=:run FOR UPDATE'),{'run':run})
    source_locked.set()
    await db.execute(text("UPDATE finn_v2_runs SET message='[redacted by finn_v2_retention]' WHERE id=:run"),{'run':run})
    await db.commit();return 'redacted'
  try:
   tasks=[asyncio.create_task(save()),asyncio.create_task(redact())]
   await asyncio.wait_for(source_locked.wait(),timeout=5);continue_source.set()
   results=await asyncio.wait_for(asyncio.gather(*tasks),timeout=10)
   assert results==[410,'redacted']
  finally:await engine.dispose()
 asyncio.run(scenario())
 with pg.control.cursor() as c:
  c.execute('SELECT question_snapshot,answer_snapshot,expected_result FROM cfo_self_assessment_cases');assert c.fetchone()==(None,None,None)
  c.execute('SELECT count(*) FROM cfo_self_assessment_reviews');assert c.fetchone()[0]==0


@pytest.mark.parametrize('pg',['orm_baseline'],indirect=True)
def test_orm_create_all_before_versioned_migration_has_full_checks_and_roundtrips(pg):
 assert pg.orm_checks_verified is True
 with pg.control.cursor() as c:c.execute(pg.migration)
 async def scenario(service,db):
  case=await service.register(owner_id=1,payload=register('finn-v2-orm-precheck'))
  saved=await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case));assert saved['revision']==1
 asyncio.run(with_service(pg,scenario))


def test_contract_projection_update_and_review_keep_source_before_case_lock_order(pg):
 from sqlalchemy import text
 run=pg.source()
 with pg.control.cursor() as c:c.execute('INSERT INTO finn_v2_runtime_contracts VALUES(%s,1,%s::jsonb)',(run,json.dumps({'response':{'content':'Volledig antwoord.\nTweede regel <b>alleen tekst</b>. ','mode':'READ'}})))
 async def scenario():
  async def setup(service,db):return await service.register(owner_id=1,payload=register(run))
  case=await with_service(pg,setup);engine=pg.engine();factory=async_sessionmaker(engine,expire_on_commit=False)
  source_read=asyncio.Event();continue_save=asyncio.Event();projection_locked=asyncio.Event()
  async def save():
   async with factory() as db:
    service=CfoSelfAssessmentService(db);original=service._source;calls=0
    async def paused(**kwargs):
     nonlocal calls
     result=await original(**kwargs);calls+=1
     if calls==1:source_read.set();await continue_save.wait()
     return result
    service._source=paused
    try:await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case));return 'saved'
    except SelfAssessmentError as exc:await db.rollback();return exc.status
  async def project():
   await source_read.wait()
   async with factory() as db:
    await db.execute(text('SELECT run_id FROM finn_v2_runtime_contracts WHERE run_id=:run FOR UPDATE'),{'run':run});projection_locked.set()
    await db.execute(text("UPDATE finn_v2_runtime_contracts SET terminal_projection_json=jsonb_set(terminal_projection_json,'{response,content}',to_jsonb('changed'::text)) WHERE run_id=:run"),{'run':run})
    await db.commit();return 'changed'
  try:
   tasks=[asyncio.create_task(save()),asyncio.create_task(project())]
   await asyncio.wait_for(projection_locked.wait(),timeout=5);continue_save.set()
   results=await asyncio.wait_for(asyncio.gather(*tasks),timeout=10)
   assert results[0] in ('saved',410) and results[1]=='changed'
  finally:await engine.dispose()
 asyncio.run(scenario())
 with pg.control.cursor() as c:
  c.execute('SELECT question_snapshot,answer_snapshot,expected_result FROM cfo_self_assessment_cases');assert c.fetchone()==(None,None,None)
  c.execute("SELECT count(*) FROM cfo_self_assessment_reviews WHERE notes_json<>'{}'::jsonb");assert c.fetchone()[0]==0


@pytest.mark.parametrize('bad',["false",0,{},[]])
def test_source_confirmation_required_cannot_coerce_an_untyped_false(pg,bad):
 run=pg.source(response={'confirmation_required':bad})
 async def scenario(service,db):
  with pytest.raises(SelfAssessmentError,match='INELIGIBLE'):await service.register(owner_id=1,payload=register(run))
 asyncio.run(with_service(pg,scenario))


def test_ordinary_intake_or_projection_metadata_does_not_erase_designated_answer(pg):
 run=pg.source()
 with pg.control.cursor() as c:c.execute('INSERT INTO finn_v2_runtime_contracts VALUES(%s,1,%s::jsonb)',(run,json.dumps({'response':{'content':'Volledig antwoord.\nTweede regel <b>alleen tekst</b>. ','mode':'READ'}})))
 async def setup(service,db):
  case=await service.register(owner_id=1,payload=register(run));return await service.save_review(case_id=case['case_id'],owner_id=1,payload=review(case))
 case=asyncio.run(with_service(pg,setup))
 with pg.control.cursor() as c:
  c.execute("UPDATE finn_v2_runs SET quality_metadata_json=quality_metadata_json||%s::jsonb WHERE id=%s",(json.dumps({'configured_model_id':'gpt-other-config'}),run))
  c.execute("UPDATE finn_v2_runtime_contracts SET terminal_projection_json=jsonb_set(terminal_projection_json,'{response,verifier_status}',to_jsonb('not_run'::text)) WHERE run_id=%s",(run,))
 async def check(service,db):
  saved=await service.detail(case_id=case['case_id'],owner_id=1);assert saved['answer']==case['answer'] and saved['revision']==1
 asyncio.run(with_service(pg,check))
