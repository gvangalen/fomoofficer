"""The queued renderer must not revoke the content capability it consumes."""
import asyncio
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from backend.services import report_snapshot_service as snapshots
from backend.services.report_service import ReportService
from backend.celery_task.celery_task_generate_pdf import _update_snapshot_status


def test_complete_snapshot_commits_before_pdf_dispatch(monkeypatch):
    events=[]
    class Cursor:
        calls=0
        def __enter__(self): return self
        def __exit__(self,*_): pass
        def execute(self,sql,params):
            events.append(('sql',str(sql),params))
        def fetchone(self):
            self.calls+=1
            return None if self.calls==1 else (17,)
    cursor=Cursor()
    conn=SimpleNamespace(cursor=lambda:cursor,commit=lambda:events.append(('commit',)),rollback=lambda:events.append(('rollback',)),close=lambda:None)
    monkeypatch.setattr(snapshots,'get_db_connection',lambda:conn)
    monkeypatch.setattr(snapshots.generate_report_pdf,'delay',lambda snapshot_id:events.append(('dispatch',snapshot_id)))
    identifier,token=snapshots.create_report_snapshot(7,'daily',42,{'report_date':'2026-12-19','summary':'Saved facts'})
    assert identifier==17 and token
    insertion=next(event for event in events if event[0]=='sql' and 'INSERT' in event[1])
    assert "'ready'" in insertion[1] and insertion[2][:3]==(7,'daily',42)
    assert events.index(('commit',))<events.index(('dispatch',17))


@pytest.mark.parametrize('report_id,payload',[(0,{'summary':'facts'}),(-1,{'summary':'facts'}),(True,{'summary':'facts'}),(1,{}),(1,None)])
def test_incomplete_or_unbound_snapshot_never_gets_a_content_capability(monkeypatch,report_id,payload):
    monkeypatch.setattr(snapshots,'get_db_connection',lambda:pytest.fail('must refuse before database access'))
    with pytest.raises(ValueError):snapshots.create_report_snapshot(7,'daily',report_id,payload)


@pytest.mark.parametrize('pdf_stage',['generating','failed','ready'])
def test_pdf_progress_never_changes_snapshot_content_readiness(pdf_stage):
    captured=[]
    class Cursor:
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def execute(self,sql,params):captured.append((str(sql),params))
    _update_snapshot_status(SimpleNamespace(cursor=Cursor),17,status=pdf_stage)
    sql,params=captured[0]
    assert 'status =' not in sql
    assert params[0] is (pdf_stage=='ready')


@pytest.mark.parametrize('state,expired,expected',[('ready',False,None),('pending',False,ValueError),('generating',False,ValueError),('failed',False,ValueError),('ready',True,PermissionError)])
def test_public_content_keeps_status_and_expiry_guards(state,expired,expected):
    payload={'summary':'committed facts'}
    repo=SimpleNamespace(get_public_snapshot=AsyncMock(return_value={'status':state,'valid_until':datetime.utcnow()+timedelta(hours=-1 if expired else 1),'report_json':payload}))
    service=ReportService(repo)
    if expected:
        with pytest.raises(expected):asyncio.run(service.get_public_report('test-capability'))
    else:assert asyncio.run(service.get_public_report('test-capability'))==payload
    repo.get_public_snapshot.assert_awaited_once_with('test-capability')


def test_unknown_snapshot_capability_remains_rejected():
    service=ReportService(SimpleNamespace(get_public_snapshot=AsyncMock(return_value=None)))
    with pytest.raises(KeyError):asyncio.run(service.get_public_report('unknown'))


@pytest.mark.parametrize('saved,expected',[
    ({'id':42,'report_date':datetime(2026,12,19).date()},42),
    ({'report_date':datetime(2026,12,19).date()},20261219),
    ({'report_date':datetime(2026,12,20).date()},20261220),
])
def test_daily_writer_keeps_snapshot_identity_on_legacy_tables_without_id(saved,expected):
    from backend.infrastructure.repositories.daily_report_repository import DailyReportWriteRepository
    executed=[]
    class DB:
        def execute(self,stmt,params):
            executed.append(str(stmt))
            return SimpleNamespace(mappings=lambda:SimpleNamespace(one=lambda:saved))
    identity=DailyReportWriteRepository(DB()).upsert_daily_report(user_id=7,report_date=saved['report_date'],sections={},price=None,change_24h=None,volume=None,macro_score=None,technical_score=None,market_score=None,setup_score=None)
    assert identity==expected
    assert 'RETURNING id' not in executed[0]
