"""Offline fail-closed tests for the one-time production Ops transport."""
import importlib.util
import json
from pathlib import Path
from unittest.mock import patch

import pytest

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('quality_ops_runner', ROOT / 'ops/quality/run_published_quality_import.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)
SHA = 'a' * 40


def run(path='.github/workflows/deploy.yml', event='workflow_run'):
    return {'id': 42, 'head_sha': SHA, 'head_branch': 'main', 'path': path, 'event': event,
            'status': 'completed', 'conclusion': 'success', 'head_repository': {'full_name': runner.REPO},
            'actor': {'login': runner.OWNER}, 'triggering_actor': {'login': runner.OWNER}}


class Response:
    status = 200
    def __init__(self, value): self.value = value
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self, *args): return json.dumps(self.value).encode()


def fake_api(path):
    if path == '/git/ref/heads/main': return {'object': {'sha': SHA}}
    if path == '/actions/runs/42': return run()
    if 'deploy.yml/runs' in path: return {'workflow_runs': [run()]}
    if 'ci.yml/runs' in path: return {'workflow_runs': [run('.github/workflows/ci.yml', 'push')]}
    raise AssertionError('unexpected API')


def public(url, **kwargs):
    return Response({'build': {'commit_sha': SHA}, 'status': 'ok', 'app_env': 'production'}
                    if url.endswith('/api/health') else {'commit_sha': SHA})


@pytest.fixture
def context(monkeypatch):
    monkeypatch.setenv('GITHUB_REPOSITORY', runner.REPO)
    monkeypatch.setenv('GITHUB_EVENT_NAME', 'workflow_run')
    monkeypatch.setattr(runner, 'eligible_marker', lambda sha: True)
    monkeypatch.setattr(runner, 'github', fake_api)
    monkeypatch.setattr(runner, 'urlopen', public)
    return {'workflow_run': run()}


def test_exact_owner_ci_deploy_and_nested_public_build(context):
    assert runner.verify_release(context) == SHA


@pytest.mark.parametrize('key,value', [
    ('head_branch', 'feature'), ('head_sha', 'bad'), ('event', 'workflow_dispatch'),
    ('conclusion', 'failure'), ('status', 'in_progress'), ('path', 'other.yml'),
    ('head_repository', {'full_name': 'attacker/fork'}),
    ('actor', {'login': 'github-actions[bot]'}), ('triggering_actor', {'login': 'other'}),
])
def test_untrusted_event_fails_before_network(context, monkeypatch, key, value):
    context['workflow_run'][key] = value
    monkeypatch.setattr(runner, 'github', lambda path: pytest.fail('must not read API'))
    with pytest.raises(runner.Rejected): runner.verify_release(context)


def test_later_release_with_unchanged_marker_is_noop(context, monkeypatch):
    monkeypatch.setattr(runner, 'eligible_marker', lambda sha: False)
    monkeypatch.setattr(runner, 'github', lambda path: pytest.fail('must not read API'))
    assert runner.verify_release(context) is None


@pytest.mark.parametrize('variant', ['main_moved', 'newer_pending_deploy', 'ci_failed', 'api_actor_changed'])
def test_stale_identity_and_pending_deploy_fail(context, monkeypatch, variant):
    def api(path):
        value = fake_api(path)
        if variant == 'main_moved' and 'git/ref' in path: value['object']['sha'] = 'b' * 40
        if variant == 'newer_pending_deploy' and 'deploy.yml/runs' in path:
            value['workflow_runs'].insert(0, {'id': 43, 'status': 'queued'})
        if variant == 'ci_failed' and 'ci.yml/runs' in path: value['workflow_runs'][0]['conclusion'] = 'failure'
        if variant == 'api_actor_changed' and path == '/actions/runs/42': value['actor']['login'] = 'other'
        return value
    monkeypatch.setattr(runner, 'github', api)
    with pytest.raises(runner.Rejected): runner.verify_release(context)


@pytest.mark.parametrize('payload', [{'commit_sha': SHA}, {'build': {'commit_sha': 'b' * 40}, 'status': 'ok', 'app_env': 'production'},
                                     {'build': {'commit_sha': SHA}, 'status': 'ok', 'app_env': 'staging'}])
def test_missing_or_wrong_live_identity_fails(context, monkeypatch, payload):
    monkeypatch.setattr(runner, 'urlopen', lambda *args, **kwargs: Response(payload))
    with pytest.raises(runner.Rejected): runner.verify_release(context)


def test_plan_change_and_exact_contents_both_required(tmp_path, monkeypatch):
    marker = tmp_path / runner.MARKER; marker.parent.mkdir(parents=True); marker.write_text(runner.PLAN)
    monkeypatch.setattr(runner, 'ROOT', tmp_path)
    monkeypatch.setattr(runner, 'command', lambda args: (SHA + '\n').encode() if args[1] == 'rev-parse' else (runner.MARKER + '\n').encode())
    assert runner.eligible_marker(SHA)
    marker.write_text(runner.PLAN + 'extra')
    with pytest.raises(runner.Rejected): runner.eligible_marker(SHA)


def test_bundle_wrong_published_bytes_rejected_before_transport(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, 'command', lambda args, **kwargs: b'wrong')
    with pytest.raises(runner.Rejected): runner.make_bundle(tmp_path)
    assert list(tmp_path.iterdir()) == []


def test_remote_requires_existing_runtime_and_server_marker():
    assert 'BACKEND_RUNTIME_REQUIRE_EXISTING=1' in runner.REMOTE
    assert '/home/ubuntu/ops/deploy/LAST_GOOD_COMMIT' in runner.REMOTE
    assert 'git rev-parse HEAD' in runner.REMOTE
    assert 'pip install' not in runner.REMOTE and 'pm2' not in runner.REMOTE


def test_workflow_fixed_trigger_minimal_permissions_and_shared_lock():
    import yaml
    value = yaml.safe_load((ROOT / '.github/workflows/cfo-quality-history-import.yml').read_text())
    trigger = value.get('on', value.get(True))
    assert set(trigger) == {'workflow_run'}
    assert trigger['workflow_run']['workflows'] == ['Auto Deploy']
    assert value['permissions'] == {'actions': 'read', 'contents': 'read'}
    assert value['concurrency'] == {'group': 'auto-deploy-production', 'cancel-in-progress': False}
    job = value['jobs']['fixed-import']
    assert 'actor.login == github.repository_owner' in job['if']
    assert 'triggering_actor.login == github.repository_owner' in job['if']
    artifact = job['steps'][-1]
    assert artifact['with']['path'].endswith('/cfo-quality-published-import-receipt.json')


def receipt():
    return {'schema_version': 'cfo_quality_published_import_receipt.v1', 'expected_release': SHA,
            'mode': 'import', 'validated_batches': 2, 'imported': 2, 'already_imported': 0,
            'aggregate': dict(runner.EXPECTED_AGGREGATE), 'commit_verified': True}


def test_exact_receipt_and_idempotent_receipt():
    value = receipt()
    assert runner.validate_receipt(json.dumps(value), SHA) == value
    value.update(imported=0, already_imported=2)
    assert runner.validate_receipt(json.dumps(value), SHA) == value


@pytest.mark.parametrize('field,value', [('mode', 'dry_run'), ('commit_verified', False), ('validated_batches', True),
    ('imported', True), ('imported', 0), ('expected_release', 'b' * 40), ('extra', 'untrusted output')])
def test_closed_receipt_rejects_bad_semantics(field, value):
    payload = receipt(); payload[field] = value
    with pytest.raises(runner.Rejected): runner.validate_receipt(json.dumps(payload), SHA)


def test_receipt_rejects_missing_failure_and_extra_aggregate():
    for key, value in [('stage_fail', 0), ('secret', 'must never upload')]:
        payload = receipt(); payload['aggregate'][key] = value
        with pytest.raises(runner.Rejected): runner.validate_receipt(json.dumps(payload), SHA)


def test_server_settings_cannot_replace_expected_context():
    script = runner.REMOTE
    assert 'readonly CFO_HISTORY_EXPECTED_SHA=' in script
    assert "Path('/home/ubuntu/.secrets/trading.env')" in script
    assert 'stat.S_IMODE(s.st_mode) in (0o400, 0o600)' in script
    assert script.index('CHECK_PRIVATE_SETTINGS') < script.index('source /home/ubuntu/.secrets/trading.env')
    assert script.rindex('git rev-parse HEAD') > script.index('source /home/ubuntu/.secrets/trading.env')
