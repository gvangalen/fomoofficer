import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
HELPER = ROOT / 'ops/deploy/prepare_backend_runtime.sh'


def run_helper(root, **overrides):
    env = {k:v for k,v in os.environ.items() if k not in {'BACKEND_PYTHON_BIN','BACKEND_VENV_DIR','CELERY_BIN','PYTHONHOME','PYTHONPATH'}}
    env.update({"BACKEND_BASE_PYTHON_BIN":sys.executable, **overrides})
    return subprocess.run(['bash','-c','source "$1" "$2" production; printf "%s" "$BACKEND_PYTHON_BIN"','test',str(HELPER),str(root)],env=env,text=True,capture_output=True)


def fixture_root(tmp_path, contents='locked-requirements'):
    p=tmp_path/'backend/fomoofficer-backend/backend/requirements.txt'
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(contents)
    return tmp_path


def test_backend_runtime_is_isolated_and_lock_revision_changes_do_not_mutate_old_runtime(tmp_path):
    root=fixture_root(tmp_path)
    first=run_helper(root)
    assert first.returncode == 0, first.stderr
    python=Path(first.stdout)
    assert python == root/'.venvs'/f'backend-production-{hashlib.sha256(b"locked-requirements").hexdigest()[:16]}'/'bin/python'
    evidence=json.loads(subprocess.check_output([str(python),'-c','import json,sys,site; print(json.dumps({"venv":sys.prefix!=sys.base_prefix,"user_site":site.ENABLE_USER_SITE,"version":list(sys.version_info[:2])}))']))
    assert evidence['venv'] and evidence['user_site'] is False
    assert evidence['version'] >= [3,11]
    marker=python.parent.parent/'keep-current-runtime'
    marker.write_text('running')
    fixture_root(root,'updated-lock')
    second=run_helper(root)
    assert second.returncode == 0,second.stderr
    assert second.stdout != first.stdout
    assert marker.read_text()=='running'


def test_unsupported_python_fails_before_creating_runtime(tmp_path):
    root=fixture_root(tmp_path)
    fake=tmp_path/'unsupported-python'
    fake.write_text('#!/bin/sh\nexit 1\n');fake.chmod(0o700)
    result=run_helper(root,BACKEND_BASE_PYTHON_BIN=str(fake))
    assert result.returncode != 0
    assert not (root/'.venvs').exists()


def test_global_celery_override_fails_closed_before_runtime_creation(tmp_path):
    root=fixture_root(tmp_path)
    result=run_helper(root,CELERY_BIN='/home/ubuntu/.local/bin/celery')
    assert result.returncode != 0
    assert not (root/'.venvs').exists()


def test_api_workers_and_beat_use_same_environment_specific_python():
    code='const c=require("./ops/deploy/ecosystem.shared"); console.log(JSON.stringify([c.createEcosystem("production"),c.createEcosystem("staging")]))'
    env={k:v for k,v in os.environ.items() if k not in {'BACKEND_PYTHON_BIN','BACKEND_VENV_DIR','CELERY_BIN'}}
    env['REMOTE_DIR']='/srv/fomoofficer'
    production,staging=json.loads(subprocess.check_output(['node','-e',code],cwd=ROOT,env=env,text=True))
    interpreters=[]
    for config in [production,staging]:
        apps=[a for a in config['apps'] if not a['name'].startswith('frontend')]
        assert len({a['script'] for a in apps})==1
        python=apps[0]['script'];interpreters.append(python)
        for a in apps:
            assert a['interpreter']=='none'
            assert a['args'].startswith('-m uvicorn ' if a['name'].startswith('backend') else '-m celery ')
            assert a['env']['PYTHONNOUSERSITE']=='1'
            assert a['env']['PATH'].startswith(str(Path(python).parent)+':')
    assert interpreters[0]!=interpreters[1]


def test_remote_python_version_preflight_runs_before_checkout():
    source=(ROOT/'ops/deploy/deploy_env.sh').read_text()
    line=next(l for l in source.splitlines() if '"Provision backend Python >=3.11 before deployment' in l)
    assert source.index(line) < source.index("git reset --hard '$TARGET_COMMIT_FULL'")
    # Exercise both shell-quoting layers used by the SSH command.
    remote=subprocess.check_output(['bash','-c','printf "%s" "'+line+'"'],text=True)
    env={**os.environ,'BACKEND_BASE_PYTHON_BIN':sys.executable}
    assert subprocess.run(['bash','-c',remote],env=env,capture_output=True).returncode==0
    env['BACKEND_BASE_PYTHON_BIN']='/not/a/provisioned/python'
    assert subprocess.run(['bash','-c',remote],env=env,capture_output=True).returncode!=0


def test_legacy_rollback_restores_global_runtime_environment():
    source=(ROOT/'ops/deploy/rollback_env.sh').read_text()
    function=source.split('restore_legacy_runtime_environment() {',1)[1].split('\n}',1)[0]
    script='''
REMOTE_DIR=/srv/fomoofficer
LEGACY_RUNTIME_PATH=/usr/bin:/bin
LEGACY_CELERY_BIN=/home/ubuntu/.local/bin/celery
LEGACY_BACKEND_PYTHON_BIN=
LEGACY_BACKEND_VENV_DIR=
PATH=/srv/fomoofficer/.venvs/backend-production-new/bin:$PATH
BACKEND_PYTHON_BIN=/srv/fomoofficer/.venvs/backend-production-new/bin/python
BACKEND_VENV_DIR=/srv/fomoofficer/.venvs/backend-production-new
CELERY_BIN=/srv/fomoofficer/.venvs/backend-production-new/bin/celery
PYTHONNOUSERSITE=1
VIRTUAL_ENV=$BACKEND_VENV_DIR
restore_legacy_runtime_environment() {'''+function+'''
}
restore_legacy_runtime_environment
printf '%s|%s|%s|%s|%s' "$PATH" "$CELERY_BIN" "${BACKEND_PYTHON_BIN-UNSET}" "${PYTHONNOUSERSITE-UNSET}" "${VIRTUAL_ENV-UNSET}"
'''
    output=subprocess.check_output(['bash','-c',script],text=True)
    assert output=='/usr/bin:/bin|/home/ubuntu/.local/bin/celery|UNSET|UNSET|UNSET'
    assert source.index('git reset --hard "$ROLLBACK_COMMIT"') < source.index('BACKEND_RUNTIME_REQUIRE_EXISTING=1 source')


def test_rollback_requires_existing_runtime_and_never_installs_one(tmp_path):
    root=fixture_root(tmp_path)
    result=run_helper(root,BACKEND_RUNTIME_REQUIRE_EXISTING='1')
    assert result.returncode != 0
    assert not (root/'.venvs').exists()
    assert 'Rollback runtime missing' in result.stderr


def test_rollback_reconciles_before_reload_and_fails_closed():
    source=(ROOT/'ops/deploy/rollback_env.sh').read_text()
    reconcile='node "$PRE_ROLLBACK_PM2_RECONCILER" "$PM2_CONFIG"'
    reload='pm2 startOrReload "$PM2_CONFIG" --update-env'
    assert source.index(reconcile) < source.index(reload)
    assert source.index(reconcile) < source.index('check_pm2_apps_online', source.index(reload))
    assert 'set -euo pipefail' in source
    script = ("set -euo pipefail\nPRE_ROLLBACK_PM2_RECONCILER=helper.js\nPM2_CONFIG=config.js\n"
              "node() { return 17; }\npm2() { echo unexpected_reload; }\n"
              + reconcile + "\n" + reload + "\n")
    result = subprocess.run(['bash', '-c', script], text=True, capture_output=True)
    assert result.returncode == 17
    assert 'unexpected_reload' not in result.stdout
