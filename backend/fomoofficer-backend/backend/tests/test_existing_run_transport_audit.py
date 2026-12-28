"""Read-audit transport, auth cleanup and dispatch safety regression tests."""
import io
import json
import os
import subprocess
import urllib.error
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from backend.scripts import run_finn_production_qa as audit


def args(**overrides):
    fields = dict(run_label='audit-existing-'+'a'*32, base_url='https://fomoofficer.com',
                  manifest_id='none', manifest_bundle_path=None)
    return SimpleNamespace(**(fields | overrides))


@pytest.mark.parametrize('override', [dict(run_label='../../private'), dict(manifest_id='sealed'),
    dict(manifest_bundle_path='/private'), dict(base_url='https://evil.example'),
    dict(base_url='https://fomoofficer.com.evil.example')])
def test_scope_rejects_untrusted_inputs_without_session(override):
    with pytest.raises(ValueError, match='scope_invalid'):
        audit.validate_existing_run_audit(args(**override))


@pytest.mark.parametrize('flag', ['FINN_QA_ALLOW_FIXTURE_ACTIONS','FINN_QA_ALLOW_FIXTURE_EXECUTION'])
def test_write_flags_are_rejected(monkeypatch, flag):
    monkeypatch.setenv(flag, '1')
    with pytest.raises(ValueError, match='scope_invalid'):
        audit.validate_existing_run_audit(args())


def envelope():
    return dict(run_id='own', status='completed',response=dict(mode='READ',proposal_id=None,
                content='private answer'),policy=dict(execute_allowed=False))


@pytest.mark.parametrize('failure', [None,'mismatch','foreign_poll','foreign_stream','action','wrong_run'])
def test_exact_transport_equality_and_negative_owner_reads(monkeypatch, failure):
    cleaned=[]
    @contextmanager
    def session(_):
        try: yield 'private token', 'own'
        finally: cleaned.append(True)
    monkeypatch.setattr(audit, 'existing_run_audit_session',session)
    monkeypatch.setattr(audit, 'authenticated_preflight', lambda **_:dict(fixture_authenticated=True))
    calls=[]
    def read(**kw):
        calls.append(kw)
        if cleaned:
            return 401, {}
        if kw.get('negative'):
            bad=(failure=='foreign_poll' and not kw.get('sse') or
                 failure=='foreign_stream' and kw.get('sse'))
            return (200 if bad else 404), {}
        value=envelope()
        if failure=='mismatch' and kw.get('sse'): value['response']['content']='different'
        if failure=='action': value['policy']['execute_allowed']=True
        if failure=='wrong_run': value['run_id']='another'
        return 200,value
    monkeypatch.setattr(audit,'existing_run_audit_get',read)
    report=audit.audit_existing_run_transports(args())
    assert report['passed'] is (failure is None)
    assert cleaned==[True] and report['auth_session_revoked']
    assert len(calls)==5 and all(c['token']=='private token' for c in calls)
    assert 'private answer' not in json.dumps(report) and 'private token' not in json.dumps(report)
    assert 'content' not in report


@pytest.mark.parametrize('unsafe', ['marker','inactive','unverified','keys','live','role','missing_read','same_owner',None])
def test_session_guard_and_revocation_on_transport_exception(monkeypatch, unsafe):
    from backend.infrastructure import database
    from backend.utils import auth_utils
    monkeypatch.setenv('FINN_QA_USER_ID','42')
    row=dict(role='user',is_active=True,email_verified_at=datetime.now(),
        ai_preferences=dict(qa_fixture='finn_production_qa_v1'),has_keys=False,has_live_bots=False)
    if unsafe=='marker': row['ai_preferences']={}
    if unsafe=='inactive': row['is_active']=False
    if unsafe=='unverified': row['email_verified_at']=None
    if unsafe=='keys': row['has_keys']=True
    if unsafe=='live': row['has_live_bots']=True
    if unsafe=='role': row['role']='admin'
    queries=[]
    class DB:
        def __enter__(self):return self
        def __exit__(self,*_):pass
        def commit(self):pass
        def execute(self, query, params):
            q=str(query); queries.append((q,params))
            result=Mock(); result.rowcount=1
            result.mappings.return_value.one_or_none.return_value=row
            if 'SELECT r.id' in q:
                assert 'c.user_id=r.user_id' in q and 'r.user_id=:owner' in q
                assert 'finn_v2_proposals' in q and "execute_allowed'='false'" in q
                result.scalar_one_or_none.return_value=None if unsafe=='missing_read' else 'own'
            if 'SELECT EXISTS' in q:
                assert 'user_id<>:owner' in q
                result.scalar_one.return_value=unsafe!='same_owner'
            return result
    monkeypatch.setattr(database,'SessionLocal',DB)
    monkeypatch.setattr(auth_utils,'SECRET_KEY','synthetic-transport-audit-secret-only')
    minted=[]
    create_real_token=auth_utils.create_token
    def tracking_token(claims,ttl,kind):
        minted.append((claims,ttl,kind))
        return create_real_token(claims,ttl,kind)
    monkeypatch.setattr(auth_utils,'create_token',tracking_token)
    if unsafe:
        with pytest.raises(RuntimeError):
            with audit.existing_run_audit_session('other'):
                pytest.fail('Unsafe fixture admitted')
        assert not minted and not any('INSERT' in q for q,_ in queries)
    else:
        with pytest.raises(ValueError,match='simulated_transport_failure'):
            with audit.existing_run_audit_session('other') as (issued_token, own):
                claims=auth_utils.decode_token(issued_token)
                assert own=='own' and claims['sub']=='42'
                assert claims['type']=='access' and claims['sid'].startswith('qa-read-audit-')
                raise ValueError('simulated_transport_failure')
        assert minted[0][0]['sid'].startswith('qa-read-audit-')
        assert minted[0][1].total_seconds()==300
        inserts=[p for q,p in queries if 'INSERT' in q]
        revokes=[p for q,p in queries if 'UPDATE auth_refresh_sessions' in q]
        assert len(inserts)==len(revokes)==1
        assert inserts[0]['sid']==revokes[0]['sid'] and revokes[0]['owner']==42


def test_audit_http_uses_no_redirect_and_discards_foreign_content(monkeypatch):
    response=Mock(); response.__enter__=Mock(return_value=response); response.__exit__=Mock()
    response.status=200
    opener=Mock(); opener.open.return_value=response
    def build(handler):
        assert handler.redirect_request(None,None,None,None,None,None) is None
        return opener
    monkeypatch.setattr(audit.urllib.request,'build_opener',build)
    assert audit.existing_run_audit_get(url='https://fomoofficer.com/api/x',token='secret',negative=True)==(200,{})
    response.read.assert_not_called();response.readline.assert_not_called()


def test_audit_http_parses_real_sse_framing_and_bounds_body(monkeypatch):
    response=Mock(); response.__enter__=Mock(return_value=response); response.__exit__=Mock()
    response.status=200; response.headers.get_content_type.return_value='text/event-stream'
    response.readline.side_effect=[b'event: run.completed\n', b'data: '+json.dumps(envelope()).encode()+b'\n',b'\n']
    opener=Mock();opener.open.return_value=response
    monkeypatch.setattr(audit.urllib.request,'build_opener',lambda *_:opener)
    assert audit.existing_run_audit_get(url='https://fomoofficer.com/api/x',token='secret',sse=True)==(200,envelope())
    response.read.return_value=b'x'*1048577
    assert audit.existing_run_audit_get(url='https://fomoofficer.com/api/x',token='secret')==(200,{})


def test_dispatch_rejects_writes_manifest_and_invalid_reference(tmp_path):
    root=Path(__file__).resolve().parents[4]
    gh=tmp_path/'gh'; gh.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$CAPTURE"\n');gh.chmod(0o700)
    capture=tmp_path/'capture'
    env=dict(os.environ,PATH=str(tmp_path)+':'+os.environ['PATH'],CAPTURE=str(capture),
        FINN_QA_ALLOW_FIXTURE_ACTIONS='false',FINN_QA_ALLOW_FIXTURE_EXECUTION='false')
    command=['bash',str(root/'ops/qa/run_finn_production_qa.sh'),'b'*40,
        'existing_run_transport_audit','none','audit-existing-'+'a'*32]
    assert subprocess.run(command,env=env,capture_output=True).returncode==0
    assert 'qa_base_url=https://fomoofficer.com' in capture.read_text()
    for flag in ('FINN_QA_ALLOW_FIXTURE_ACTIONS','FINN_QA_ALLOW_FIXTURE_EXECUTION'):
        capture.unlink(missing_ok=True)
        assert subprocess.run(command,env=env|{flag:'true'},capture_output=True).returncode!=0
        assert not capture.exists()
    assert subprocess.run(command[:-2]+['manifest',command[-1]],env=env,capture_output=True).returncode!=0
    assert subprocess.run(command[:-1]+['not-a-run'],env=env,capture_output=True).returncode!=0


def test_profile_error_never_exposes_arbitrary_exception():
    assert audit.profile_error_category('existing_run_transport_audit',RuntimeError('token private'))=='existing_run_audit_unavailable'


def test_main_routes_new_origin_profile_before_legacy_sidless_issuer(monkeypatch, tmp_path):
    report=tmp_path/'report.json'
    fields=vars(args()) | dict(profile='existing_run_transport_audit',release_sha='b'*40,
        checkout=str(tmp_path),release_marker=str(tmp_path/'marker'),report_path=str(report),
        workflow_run_id='123',runner_revision=None)
    monkeypatch.setattr(audit,'parse_args',lambda:SimpleNamespace(**fields))
    monkeypatch.setattr(audit,'release_identity',lambda **_:dict(matches=True))
    monkeypatch.setattr(audit,'audit_existing_run_transports',lambda _:dict(passed=True))
    monkeypatch.setattr(audit,'issue_fixture_token',lambda **_:pytest.fail('Legacy sidless issuer used'))
    assert audit.main()==0
    stored=json.loads(report.read_text())
    assert stored['outcome']=='passed' and stored['qa_status']=='COMPLETED'
    assert stored['run_label']=='existing-run-transport-audit'


def test_release_mismatch_report_redacts_reference_before_audit(monkeypatch, tmp_path):
    report=tmp_path/'report.json'
    fields=vars(args()) | dict(profile='existing_run_transport_audit',release_sha='b'*40,
        checkout=str(tmp_path),release_marker=str(tmp_path/'marker'),report_path=str(report),
        workflow_run_id='123',runner_revision=None)
    monkeypatch.setattr(audit,'parse_args',lambda:SimpleNamespace(**fields))
    monkeypatch.setattr(audit,'release_identity',lambda **_:dict(matches=False))
    monkeypatch.setattr(audit,'audit_existing_run_transports',lambda _:pytest.fail('Audit on mismatched release'))
    assert audit.main()==1
    assert 'a'*32 not in report.read_text()
    assert json.loads(report.read_text())['error_category']=='release_mismatch'
