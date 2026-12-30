"""Bounded published import Ops tests; real SQL uses only the explicit own57721lab."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import sys
import tempfile
from urllib.parse import urlparse
from uuid import uuid4

import psycopg2
import pytest
from backend.schemas.cfo_quality_schema import QualityBatchManifest
from backend.services.cfo_quality_import_service import import_manifest

ROOT = Path(__file__).resolve().parents[4]
SPEC = importlib.util.spec_from_file_location('published_quality_ops_under_test', ROOT / 'ops/quality/import_published_cfo_reviews.py')
ops = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ops)


def approved_models():
    result = []
    for item in ops.APPROVED:
        path = ROOT / f"docs/operations/cfo-quality-admin-20261230/manifests/qa-live12-{item['stem']}.json"
        raw = path.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == item['raw_manifest_sha256']
        model = QualityBatchManifest.model_validate_json(raw)
        canonical = json.dumps(model.model_dump(mode='json'), sort_keys=True, separators=(',', ':'), ensure_ascii=True)
        assert hashlib.sha256(canonical.encode()).hexdigest() == item['canonical_manifest_sha256']
        result.append((model, item['canonical_manifest_sha256']))
    return tuple(result)


@pytest.fixture
def private_directory():
    # The wrapper deliberately forbids writable/link ancestors; HOME gives CI
    # the same private hierarchy contract instead of a world-writable /tmp.
    with tempfile.TemporaryDirectory(prefix='.cfo-published-quality-test-', dir=Path.home()) as raw:
        path = Path(raw).resolve()
        path.chmod(0o700)
        yield path


def stub_bundle(directory):
    for item in ops.APPROVED:
        source = ROOT / f"docs/operations/cfo-quality-admin-20261230/manifests/qa-live12-{item['stem']}.json"
        shutil.copyfile(source, directory / source.name)
        (directory / f"qa-live12-{item['stem']}.report.md").write_bytes(b'wrong-public-report-digest')
    for path in directory.iterdir():
        path.chmod(0o600)
    return directory


def test_exact_committed_allowlist_and_grade_counts():
    validated = approved_models()
    statuses = [getattr(case, stage).status for manifest, _ in validated for case in manifest.cases for stage in ops.STAGES]
    assert statuses.count('PASS') == 95 and statuses.count('FAIL') == 1
    assert len(validated) == 2 and sum(len(m.cases) for m, _ in validated) == 24
    assert validated[1][0].cases[0].coaching.status == 'FAIL'


def test_private_fixed_bundle_fd_read_returns_only_expected_bytes(private_directory):
    stub_bundle(private_directory)
    assert set(ops.read_bundle(private_directory)) == ops.FILES


@pytest.mark.parametrize('bad_mode', [0o644, 0o400, 0o666])
def test_bundle_file_wrong_modes_rejected(private_directory, bad_mode):
    stub_bundle(private_directory)
    next(private_directory.iterdir()).chmod(bad_mode)
    with pytest.raises(ops.ImportRejected, match='BUNDLE_INVALID'):
        ops.read_bundle(private_directory)


@pytest.mark.parametrize('change', ['extra', 'missing', 'directory', 'symlink', 'hardlink', 'fifo', 'oversize'])
def test_input_entry_boundaries_reject_without_values(private_directory, change):
    stub_bundle(private_directory)
    target = private_directory / 'qa-live12-114ede.report.md'
    if change == 'extra':
        (private_directory / 'PRIVATE_SECRET_SENTINEL').write_text('PRIVATE_SECRET_SENTINEL')
    elif change == 'missing':
        target.unlink()
    elif change == 'directory':
        target.unlink(); target.mkdir(mode=0o600)
    elif change == 'symlink':
        target.unlink(); target.symlink_to(private_directory / 'qa-live12-9972afe.report.md')
    elif change == 'hardlink':
        target.unlink(); os.link(private_directory / 'qa-live12-9972afe.report.md', target)
    elif change == 'fifo':
        target.unlink(); os.mkfifo(target, 0o600)
    elif change == 'oversize':
        target.write_bytes(b'x' * (ops.MAX_FILE_BYTES + 1))
    with pytest.raises(ops.ImportRejected) as exc:
        ops.read_bundle(private_directory)
    assert str(exc.value) == 'PUBLISHED_QUALITY_BUNDLE_INVALID'


def test_private_directory_and_no_link_ancestor_required(private_directory):
    stub_bundle(private_directory)
    private_directory.chmod(0o755)
    with pytest.raises(ops.ImportRejected):
        ops.read_bundle(private_directory)
    private_directory.chmod(0o700)
    linked = private_directory / 'linked'
    linked.symlink_to(private_directory, target_is_directory=True)
    with pytest.raises(ops.ImportRejected):
        ops.read_bundle(linked)


def test_both_report_and_manifest_digest_reject_before_database(private_directory, monkeypatch):
    stub_bundle(private_directory)
    connected = []
    monkeypatch.setattr(ops, 'verify_release', lambda value: None)
    monkeypatch.setattr(ops, 'connect_database', lambda: connected.append(True))
    with pytest.raises(ops.ImportRejected, match='VALIDATION_FAILED'):
        ops.execute(private_directory, 'a' * 40)
    assert connected == []
    manifest = private_directory / 'qa-live12-114ede.json'
    manifest.write_text('{"api_key":"PRIVATE_SECRET_SENTINEL"}')
    assert ops.main(['--bundle-dir', str(private_directory), '--expected-release', 'a' * 40]) == 2
    assert connected == []


def test_dry_run_never_opens_database(monkeypatch, private_directory):
    monkeypatch.setattr(ops, 'verify_release', lambda value: None)
    monkeypatch.setattr(ops, 'validate_bundle', lambda path: approved_models())
    monkeypatch.setattr(ops, 'connect_database', lambda: pytest.fail('dry run opened database'))
    receipt = ops.execute(private_directory, 'a' * 40, dry_run=True)
    assert receipt['database_access'] is False
    assert receipt['expected_aggregate'] == ops.EXPECTED_COUNTS


def test_fixed_cli_errors_never_echo_inputs(capsys, private_directory, monkeypatch):
    assert ops.main(['--unexpected', 'PRIVATE_SECRET_SENTINEL']) == 2
    assert ops.main(['--bundle-dir', str(private_directory), '--expected-release', 'PRIVATE_SECRET_SENTINEL']) == 2
    output = capsys.readouterr()
    assert 'PRIVATE_SECRET_SENTINEL' not in output.out + output.err
    assert 'PUBLISHED_QUALITY_ARGUMENTS_INVALID' in output.out
    assert 'PUBLISHED_QUALITY_RELEASE_INVALID' in output.out


def test_expected_release_matches_server_git_head_before_db(monkeypatch):
    monkeypatch.setattr(ops.subprocess, 'run', lambda *args, **kwargs: type('Result', (), {'stdout': ('b' * 40).encode()})())
    with pytest.raises(ops.ImportRejected, match='RELEASE_MISMATCH'):
        ops.verify_release('a' * 40)
    ops.verify_release('b' * 40)


def test_connector_uses_normal_settings_but_suppresses_error_values(monkeypatch, capsys):
    from backend.utils import db
    def fail():
        print('PRIVATE_SECRET_SENTINEL')
        raise ValueError('PRIVATE_SECRET_SENTINEL')
    monkeypatch.setattr(db, 'get_db_connection', fail)
    before = os.getenv('PGCONNECT_TIMEOUT')
    with pytest.raises(ops.ImportRejected, match='DATABASE_UNAVAILABLE'):
        ops.connect_database()
    assert os.getenv('PGCONNECT_TIMEOUT') == before
    output = capsys.readouterr()
    assert 'PRIVATE_SECRET_SENTINEL' not in output.out + output.err


@pytest.fixture
def sql_lab():
    raw = os.getenv('CFO_QUALITY_TEST_DATABASE_URL', '')
    if not raw:
        pytest.skip('explicit own CFO quality57721PostgreSQL lab required')
    url = urlparse(raw.replace('postgresql+asyncpg://', 'postgresql://'))
    assert url.hostname == '127.0.0.1' and url.port == 57721 and url.path == '/cfo_quality_test'
    dsn = raw.replace('postgresql+asyncpg://', 'postgresql://')
    control = psycopg2.connect(dsn)
    control.autocommit = True
    schema = 'published_quality_test_' + uuid4().hex
    with control.cursor() as cursor:
        cursor.execute(f'CREATE SCHEMA {schema}')
        cursor.execute(f'SET search_path TO {schema}')
        cursor.execute('CREATE TABLE finn_v2_runs(id TEXT PRIMARY KEY, created_at TIMESTAMPTZ NOT NULL DEFAULT NOW())')
        spec = importlib.util.spec_from_file_location('quality_sql_migration', ROOT / 'backend/fomoofficer-backend/backend/scripts/migrations/2026_12_30_finn_v2_cfo_quality.py')
        migration = importlib.util.module_from_spec(spec); spec.loader.exec_module(migration)
        cursor.execute(migration.SQL)
    def connect():
        conn = psycopg2.connect(dsn)
        with conn.cursor() as cursor:
            cursor.execute(f'SET search_path TO {schema}')
        conn.commit()
        return conn
    try:
        yield control, connect
    finally:
        with control.cursor() as cursor:
            cursor.execute('SET search_path TO public')
            cursor.execute(f'DROP SCHEMA {schema} CASCADE')
        control.close()


def execute_committed(monkeypatch, connect, private_directory):
    monkeypatch.setattr(ops, 'verify_release', lambda value: None)
    monkeypatch.setattr(ops, 'validate_bundle', lambda path: approved_models())
    monkeypatch.setattr(ops, 'connect_database', connect)
    return ops.execute(private_directory, 'a' * 40)


def test_actual_pg_two_imports_are_atomic_idempotent_and_keep_original_negative(sql_lab, monkeypatch, private_directory):
    control, connect = sql_lab
    first = execute_committed(monkeypatch, connect, private_directory)
    assert first['imported'] == 2 and first['already_imported'] == 0
    assert first['aggregate'] == ops.EXPECTED_COUNTS
    second = execute_committed(monkeypatch, connect, private_directory)
    assert second['imported'] == 0 and second['already_imported'] == 2
    with control.cursor() as cursor:
        cursor.execute('SELECT count(*) FROM cfo_quality_review_batches')
        assert cursor.fetchone()[0] == 2
        cursor.execute("SELECT cases_json->0->'coaching'->>'status' FROM cfo_quality_review_batches WHERE batch_id=%s", (ops.APPROVED[1]['batch_id'],))
        assert cursor.fetchone()[0] == 'FAIL'


def test_actual_pg_second_conflict_rolls_back_first_import(sql_lab, monkeypatch, private_directory):
    control, connect = sql_lab
    second, _ = approved_models()[1]
    conn = connect()
    with conn:
        import_manifest(conn, second, 'a' * 64)
    conn.close()
    with pytest.raises(ops.ImportRejected, match='TRANSACTION_FAILED'):
        execute_committed(monkeypatch, connect, private_directory)
    with control.cursor() as cursor:
        cursor.execute('SELECT batch_id::text FROM cfo_quality_review_batches')
        assert cursor.fetchall() == [(str(second.batch_id),)]


def test_actual_pg_injected_second_failure_cannot_leave_half_import_or_leak_error(sql_lab, monkeypatch, private_directory, capsys):
    control, connect = sql_lab
    original = ops.import_manifest
    calls = []
    def fail_second(conn, manifest, digest):
        calls.append(manifest.batch_id)
        if len(calls) == 2:
            raise RuntimeError('PRIVATE_SECRET_SENTINEL')
        return original(conn, manifest, digest)
    monkeypatch.setattr(ops, 'import_manifest', fail_second)
    with pytest.raises(ops.ImportRejected) as exc:
        execute_committed(monkeypatch, connect, private_directory)
    assert str(exc.value) == 'PUBLISHED_QUALITY_TRANSACTION_FAILED'
    with control.cursor() as cursor:
        cursor.execute('SELECT count(*) FROM cfo_quality_review_batches')
        assert cursor.fetchone()[0] == 0
    assert 'PRIVATE_SECRET_SENTINEL' not in capsys.readouterr().out


def test_actual_published_bundle_dry_run_no_db_when_explicitly_supplied(monkeypatch):
    path = os.getenv('CFO_PUBLISHED_QUALITY_TEST_BUNDLE', '')
    if not path:
        pytest.skip('explicit root-published fixed bundle required')
    monkeypatch.setattr(ops, 'verify_release', lambda value: None)
    monkeypatch.setattr(ops, 'connect_database', lambda: pytest.fail('dry run opened database'))
    receipt = ops.execute(Path(path), 'a' * 40, dry_run=True)
    assert receipt['validated_batches'] == 2 and receipt['expected_aggregate'] == ops.EXPECTED_COUNTS


def test_actual_pg_existing_admin_projector_sees_two_historical_releases_without_improvement_claim(sql_lab, monkeypatch, private_directory):
    import asyncio
    from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
    from backend.services.admin_cfo_quality_service import AdminCfoQualityService
    control, connect = sql_lab
    execute_committed(monkeypatch, connect, private_directory)
    with control.cursor() as cursor:
        cursor.execute('SELECT current_schema()')
        schema = cursor.fetchone()[0]
    raw = os.environ['CFO_QUALITY_TEST_DATABASE_URL']
    async def observe():
        engine = create_async_engine(raw, connect_args={'server_settings': {'search_path': schema}})
        try:
            factory = async_sessionmaker(engine, expire_on_commit=False)
            async with factory() as db:
                service = AdminCfoQualityService(db)
                overview = await service.overview(days=90, dataset='qa', release=None, method='independent_qa')
                cases = await service.cases(days=90, dataset='qa', release=None, method='independent_qa', limit=25, offset=0)
        finally:
            await engine.dispose()
        assert overview['reviews']['selected_questions'] == 24
        assert overview['reviews']['fully_assessed_questions'] == 24
        assert overview['reviews']['all_four_pass_questions'] == 23
        assert sum(step['PASS'] for step in overview['reviews']['steps']) == 95
        assert sum(step['FAIL'] for step in overview['reviews']['steps']) == 1
        assert {item['release_sha'] for item in overview['releases']} == {item['release_sha'] for item in ops.APPROVED}
        assert overview['comparison']['status'] == 'INSUFFICIENT_COMPARABLE_DATA'
        assert cases['total'] == len(cases['items']) == 24
        failures = [item for item in cases['items'] if item['outcome'] == 'FAIL']
        assert len(failures) == 1 and failures[0]['first_observed_failure'] == 'coaching'
        assert failures[0]['provenance']['report_sha256'] == ops.APPROVED[1]['report_sha256']
    asyncio.run(observe())
