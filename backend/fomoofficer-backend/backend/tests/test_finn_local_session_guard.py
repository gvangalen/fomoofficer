import pytest
from backend.scripts.run_finn_v2_full_action_matrix import _assert_local_fixture_database, _create_local_user, _local_access_token


@pytest.mark.parametrize('app,db,host', [
    ('production', 'finn_parity', 'postgres'),
    ('local_finn', 'production', 'postgres'),
    ('local_finn', 'finn_parity', 'production.example.com'),
])
def test_local_fixture_writes_and_session_issuance_require_isolated_database(monkeypatch, app, db, host):
    monkeypatch.setenv('APP_ENV', app)
    monkeypatch.setenv('DB_NAME', db)
    monkeypatch.setenv('DB_HOST', host)
    for operation in (_assert_local_fixture_database, _create_local_user, lambda: _local_access_token({'id': 1})):
        with pytest.raises(RuntimeError, match='isolated_fixture_database'):
            operation()


def test_supported_isolated_database_is_allowed(monkeypatch):
    monkeypatch.setenv('APP_ENV', 'local_finn')
    monkeypatch.setenv('DB_NAME', 'finn_parity')
    monkeypatch.setenv('DB_HOST', 'postgres')
    _assert_local_fixture_database()
