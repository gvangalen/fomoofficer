"""Real isolated quality schema/import/retention proof; own loopback lab only."""
import asyncio,importlib.util,json,os
from pathlib import Path
from uuid import uuid4
from urllib.parse import urlparse
import psycopg2
import pytest
from sqlalchemy.ext.asyncio import create_async_engine,async_sessionmaker
from backend.schemas.cfo_quality_schema import QualityBatchManifest,STAGES
from backend.services.cfo_quality_import_service import import_manifest
from backend.services.cfo_quality_retention import expire_quality_reviews
from backend.services.admin_cfo_quality_service import AdminCfoQualityService

@pytest.fixture
def pg():
 raw=os.getenv('CFO_QUALITY_TEST_DATABASE_URL','')
 if not raw:pytest.skip('explicit own CFO quality PostgreSQL lab required')
 url=urlparse(raw.replace('postgresql+asyncpg://','postgresql://'))
 assert url.hostname=='127.0.0.1' and url.port==57721 and url.path=='/cfo_quality_test'
 conn=psycopg2.connect(raw.replace('postgresql+asyncpg://','postgresql://'));conn.autocommit=True
 schema='quality_test_'+uuid4().hex
 with conn.cursor() as c:
  c.execute(f'CREATE SCHEMA {schema}');c.execute(f'SET search_path TO {schema}')
  c.execute('''CREATE TABLE finn_v2_runs(id TEXT PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 completed_at TIMESTAMPTZ,status TEXT,transport TEXT,visibility TEXT DEFAULT 'visible',feature_mode TEXT,user_id BIGINT); INSERT INTO finn_v2_runs(id,status,transport)VALUES('legacy','completed','http');''')
 p=Path(__file__).parents[1]/'scripts/migrations/2026_12_30_finn_v2_cfo_quality.py'
 spec=importlib.util.spec_from_file_location('quality_migration',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 try:yield conn,schema,raw,m
 finally:
  with conn.cursor() as c:c.execute('SET search_path TO public');c.execute(f'DROP SCHEMA {schema} CASCADE')
  conn.close()


def apply(pg):
 conn,_,_,m=pg
 path=Path(__file__).parents[1]/'scripts/migrations/2026_12_31_finn_v2_turn_signals.py'
 spec=importlib.util.spec_from_file_location('turn_signals_migration',path)
 signals=importlib.util.module_from_spec(spec);spec.loader.exec_module(signals)
 with conn.cursor() as c:
  c.execute(m.SQL)
  c.execute(signals.SQL)


def manifest(batch=None,revision=1,supersedes=None):
 return QualityBatchManifest.model_validate({'schema_version':'cfo_quality.v1','rubric_version':'four_stage.v1',
 'batch_id':str(batch or uuid4()),'revision':revision,'supersedes_batch_id':str(supersedes) if supersedes else None,
 'dataset':'qa','method':'independent_qa','release_sha':'a'*40,'observed_at':'2026-12-29T00:00:00Z','observed_precision':'day',
 'selected_questions':1,'provenance':{'report_sha256':'b'*64,'evidence_commit_sha':'c'*40},
 'cases':[{'case_key':'A1',**{s:{'status':'PASS','reason_code':'verified'} for s in STAGES}}]})


def test_additive_migration_replay_never_backfills_or_changes_old_xmin(pg):
 conn,*_=pg
 with conn.cursor() as c:c.execute('SELECT xmin::text FROM finn_v2_runs');before=c.fetchone()[0]
 apply(pg);apply(pg)
 with conn.cursor() as c:
  c.execute('SELECT xmin::text,quality_metadata_json FROM finn_v2_runs');after,metadata=c.fetchone()
 assert before==after and metadata is None

@pytest.mark.parametrize('bad',[{}, {'schema_version':None},{'schema_version':3},
 {'schema_version':'wrong'},{'schema_version':'cfo_quality_intake.v1','message':'private'},
 {'schema_version':'cfo_quality_intake.v1','intake_release_sha':'private'},
 {'schema_version':'cfo_quality_intake.v1','configured_model_id':{'api_key':'secret'}},
 {'schema_version':'cfo_quality_intake.v1','configured_model_id':True},
 {'schema_version':'cfo_quality_intake.v1','intake_release_sha':1111111111111111111111111111111111111111}])
def test_db_rejects_untrusted_metadata_shapes(pg,bad):
 apply(pg);conn=pg[0]
 with conn.cursor() as c:
  with pytest.raises(psycopg2.errors.CheckViolation):c.execute('UPDATE finn_v2_runs SET quality_metadata_json=%s::jsonb',(json.dumps(bad),))


def test_import_is_digest_idempotent_append_only_and_revision_bound(pg):
 apply(pg);conn=pg[0];m=manifest()
 conn.autocommit=False
 try:
  assert import_manifest(conn,m,'d'*64)=='imported';conn.commit()
  assert import_manifest(conn,m,'d'*64)=='already_imported';conn.commit()
  with pytest.raises(ValueError,match='id_conflict'):import_manifest(conn,m,'e'*64)
  conn.rollback()
  revision=manifest(revision=2,supersedes=m.batch_id)
  assert import_manifest(conn,revision,'e'*64)=='imported';conn.commit()
  with conn.cursor() as c:
   with pytest.raises(psycopg2.errors.RaiseException):c.execute('UPDATE cfo_quality_review_batches SET selected_questions=2 WHERE batch_id=%s',(str(m.batch_id),))
  conn.rollback()
 finally:conn.autocommit=True


def test_expired_parent_payload_removed_even_with_new_live_child(pg):
 apply(pg);conn,schema,url,_=pg;p=manifest();child=manifest(revision=2,supersedes=p.batch_id)
 with conn.cursor() as c:
  c.execute('''INSERT INTO cfo_quality_review_batches(batch_id,revision,dataset,method,release_sha,rubric_version,
 observed_at,observed_precision,selected_questions,manifest_sha256,report_sha256,evidence_commit_sha,cases_json,imported_at)
 VALUES(%s,1,'qa','independent_qa',%s,'four_stage.v1',%s,'day',1,%s,%s,%s,%s::jsonb,NOW()-INTERVAL '91 days')''',
 (str(p.batch_id),'a'*40,p.observed_at,'d'*64,'b'*64,'c'*40,json.dumps([x.model_dump() for x in p.cases])))
 conn.autocommit=False
 try:assert import_manifest(conn,child,'e'*64)=='imported';conn.commit()
 finally:conn.autocommit=True
 async def expire():
  engine=create_async_engine(url,connect_args={'server_settings':{'search_path':schema}})
  try:
   async with async_sessionmaker(engine)() as db:
    result=await expire_quality_reviews(db);await db.commit()
    assert result['payloads_expired']==1
    service=AdminCfoQualityService(db)
    assert await service.detail('qa:'+str(p.batch_id)+':A1') is None
  finally:await engine.dispose()
 asyncio.run(expire())
 with conn.cursor() as c:
  c.execute('SELECT cases_json,expired_at FROM cfo_quality_review_batches WHERE batch_id=%s',(str(p.batch_id),));cases,expired=c.fetchone()
 assert cases is None and expired is not None


def test_actual_sql_technical_scope_cannot_expose_payload_or_invent_scores(pg):
 apply(pg);conn,schema,url,_=pg
 with conn.cursor() as c:
  c.execute('''INSERT INTO finn_v2_runs(id,status,transport,completed_at,quality_metadata_json)VALUES
 ('new-complete','completed','http',NOW(),%s::jsonb),('new-fail','failed','http',NOW(),%s::jsonb)''',
 (json.dumps({'schema_version':'cfo_quality_intake.v1','intake_release_sha':'a'*40,'configured_model_id':'gpt-4.1'}),)*2)
 async def work():
  engine=create_async_engine(url,connect_args={'server_settings':{'search_path':schema}})
  try:
   async with async_sessionmaker(engine)() as db:
    service=AdminCfoQualityService(db);d=await service.overview()
    assert d['technical']['total_runs']==3 and d['technical']['metadata_present']==2
    assert d['technical']['configured_model_ids']==['gpt-4.1']
    assert d['reviews']['all_four_pass_pct'] is None
    assert sum(r['technical_runs'] for r in d['trends'])==3 and d['trend_grain']=='iso_week_utc'
    page=await service.cases(limit=1,offset=1);assert page['total']==3 and len(page['items'])==1
    detail=await service.detail('run:legacy');assert detail['release_sha'] is None and detail['outcome']=='UNKNOWN'
    assert all(s['status']=='UNKNOWN' for s in detail['steps'])
    assert 'message' not in json.dumps(detail,default=str)
  finally:await engine.dispose()
 asyncio.run(work())


def test_actual_sql_revision_deduplicates_pending_to_reviewed_and_preserves_day(pg):
 from datetime import datetime,timezone
 apply(pg);conn,schema,url,_=pg
 data=manifest().model_dump(mode='json');data['observed_at']=datetime.now(timezone.utc).replace(hour=0,minute=0,second=0,microsecond=0).isoformat()
 data['cases'][0]={ 'case_key':'A1',**{s:{'status':'UNKNOWN','reason_code':'not_reviewed'} for s in STAGES}}
 first=QualityBatchManifest.model_validate(data)
 second_data=first.model_dump(mode='json');second_data.update(batch_id=str(uuid4()),revision=2,supersedes_batch_id=str(first.batch_id))
 second_data['cases'][0]={ 'case_key':'A1',**{s:{'status':'PASS','reason_code':'verified'} for s in STAGES}}
 second=QualityBatchManifest.model_validate(second_data)
 conn.autocommit=False
 try:
  assert import_manifest(conn,first,'d'*64)=='imported';assert import_manifest(conn,second,'e'*64)=='imported';conn.commit()
 finally:conn.autocommit=True
 async def work():
  engine=create_async_engine(url,connect_args={'server_settings':{'search_path':schema}})
  try:
   async with async_sessionmaker(engine)() as db:
    service=AdminCfoQualityService(db);d=await service.overview(dataset='qa')
    assert d['reviews']['selected_questions']==1 and d['reviews']['all_four_pass_pct']==100
    page=await service.cases(dataset='qa',limit=1);assert page['total']==1 and len(page['items'])==1
    item=page['items'][0];assert item['observed_precision']=='day' and item['provenance']['revision']==2
    # Earlier reviewed version remains available as historical evidence, not in current-score denominator.
    old=await service.detail('qa:'+str(first.batch_id)+':A1');assert old['outcome']=='UNKNOWN'
  finally:await engine.dispose()
 asyncio.run(work())


def test_signal_constraint_receipt_owner_replay_expiry_and_aggregates(pg):
 from backend.api.finn_v2_api import RECEIPT_SQL
 from backend.services.cfo_turn_signals import TurnSignals
 from sqlalchemy import text
 from datetime import datetime,timezone,timedelta
 apply(pg);apply(pg)
 conn,schema,url,_=pg
 stamp=datetime.now(timezone.utc)-timedelta(seconds=30)
 sample=TurnSignals("visible",1).snapshot("completed",None)
 sample.update(reads={"read_bot_status":"unavailable"},sources="unavailable",publication="different")
 with conn.cursor() as c:
  c.execute("""INSERT INTO finn_v2_runs(id,user_id,visibility,status,completed_at,quality_metadata_json,quality_signals_json)
  VALUES ('visible',1,'visible','completed',%s,'{"schema_version":"cfo_quality_intake.v1","intake_release_sha":null,"configured_model_id":null}',%s)""",(stamp,json.dumps(sample)))
  for bad in ({**sample,"asset":"PRIVATE"},{**sample,"reads":{"PRIVATE":"complete"}},
              {**sample,"reads":{"read_portfolio":["complete"]}},{**sample,"publication":None},
              {**sample,"clock":"PRIVATE"},{**sample,"v":"v2"}):
   with pytest.raises(psycopg2.errors.CheckViolation):
    c.execute("UPDATE finn_v2_runs SET quality_signals_json=%s",(json.dumps(bad),))
 async def work():
  engine=create_async_engine(url,connect_args={'server_settings':{'search_path':schema}})
  try:
   async with async_sessionmaker(engine)() as db:
    async def report(**changes):
     args=dict(owner=1,run="visible",stamp=stamp,event="mobile_different")
     return (await db.execute(text(RECEIPT_SQL),{**args,**changes})).rowcount
    for changes in (dict(owner=2),dict(run="absent"),dict(stamp=stamp-timedelta(seconds=1))):
     assert await report(**changes)==0
    for condition in ("visibility='hidden'", "status='running'", "completed_at=NOW()-INTERVAL '25 hours'"):
     async with db.begin_nested() as sp:
      await db.execute(text("UPDATE finn_v2_runs SET "+condition+" WHERE id='visible'"))
      assert await report()==0
      await sp.rollback()
    assert await report()==1 and await report(event="web_equal")==0
    service=AdminCfoQualityService(db)
    metrics=(await service.overview())["technical"]
    assert metrics["observed_turns"]==1
    assert metrics["signals"]["publication"]==dict(equal=0,different=1,unknown=1)
    assert metrics["signals"]["client"]["mobile_different"]==1
    detail=await service.detail("run:visible")
    assert detail["technical"]["signals"]=={**sample,"client":"mobile_different"}
    await db.execute(text("UPDATE finn_v2_runs SET quality_signals_json=NULL, quality_metadata_json=NULL"))
    assert await report()==0
  finally:await engine.dispose()
 asyncio.run(work())
