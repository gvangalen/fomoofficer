from types import SimpleNamespace
import pytest
from backend.scripts import bootstrap_local_report_schema as bootstrap

@pytest.mark.parametrize('app_env,host,database,username', [
    ('production','127.0.0.1','finn_local','finn_local'),
    ('local_finn','remote.example','finn_local','finn_local'),
    ('local_finn','127.0.0.1','production','finn_local'),
    ('local_finn','127.0.0.1','finn_local','postgres'),
])
def test_local_report_bootstrap_refuses_other_environments(monkeypatch, app_env, host, database, username):
    monkeypatch.setenv('APP_ENV', app_env)
    monkeypatch.setattr(bootstrap,'sync_engine',SimpleNamespace(url=SimpleNamespace(host=host,database=database,username=username)))
    with pytest.raises(RuntimeError): bootstrap.require_disposable_database()

def test_local_report_bootstrap_accepts_only_disposable_engine(monkeypatch):
    monkeypatch.setenv('APP_ENV','local_finn')
    monkeypatch.setattr(bootstrap,'sync_engine',SimpleNamespace(url=SimpleNamespace(host='127.0.0.1',database='finn_local',username='finn_local')))
    bootstrap.require_disposable_database()
