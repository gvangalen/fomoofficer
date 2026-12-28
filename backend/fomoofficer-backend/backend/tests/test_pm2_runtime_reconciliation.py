import json
from pathlib import Path
import subprocess

import pytest

ROOT=Path(__file__).resolve().parents[4]


def plan(apps,running,only=()):
    code='const f=require("./ops/deploy/reconcile_pm2_runtime.js");console.log(JSON.stringify(f.planRecreations(...JSON.parse(process.argv[1]))))'
    return json.loads(subprocess.check_output(['node','-e',code,json.dumps([apps,running,list(only)])],cwd=ROOT,text=True))


def app(name,script,interpreter='none',cwd='/srv/app'):
    return dict(name=name,script=script,interpreter=interpreter,cwd=cwd)


def running(name,script,interpreter='none',cwd='/srv/app'):
    return dict(name=name,pm2_env=dict(pm_exec_path=script,exec_interpreter=interpreter,pm_cwd=cwd))


def test_venv_transition_recreates_all_changed_processes_both_directions():
    legacy='/home/ubuntu/.local/bin/celery';venv='/srv/app/.venvs/backend-production-lock/bin/python'
    old=[running('worker',legacy),running('beat',legacy),running('backend','/usr/bin/python3')]
    new=[app('worker',venv),app('beat',venv),app('backend',venv)]
    assert plan(new,old)==['worker','beat','backend']
    assert plan([app('worker',legacy)],[running('worker',venv)])==['worker']


def test_new_venv_hash_is_not_collapsed_to_base_python_and_unchanged_process_is_kept():
    old='/srv/app/.venvs/backend-production-old/bin/python';new='/srv/app/.venvs/backend-production-new/bin/python'
    assert plan([app('worker',new)],[running('worker',old)])==['worker']
    assert plan([app('worker',new)],[running('worker',new)])==[]
    assert plan([app('worker',new)],[])==[]


def test_interpreter_and_cwd_changes_recreate_but_backend_scope_preserves_frontend():
    apps=[app('backend','/usr/bin/python3',cwd='/srv/new'),app('frontend','/srv/app/server.js','/usr/bin/node')]
    old=[running('backend','/usr/bin/python3'),running('frontend','/srv/app/server.js','/old/node')]
    assert plan(apps,old)==['backend','frontend']
    assert plan(apps,old,['backend'])==['backend']


def test_actual_pm2_cli_deletes_stale_worker_before_start_without_logging_environment(tmp_path):
    config=tmp_path/'config.js';config.write_text('module.exports={apps:[{name:"worker",script:"/new/python",interpreter:"none",cwd:"/srv/app"}]}')
    pm2=tmp_path/'pm2';audit=tmp_path/'calls'
    pm2.write_text('#!/bin/sh\nif [ "$1" = jlist ]; then printf \'%s\' \'[{"name":"worker","pm2_env":{"pm_exec_path":"/old/celery","exec_interpreter":"none","pm_cwd":"/srv/app","env":{"SECRET":"must-not-print"}}}]\'; else printf "%s\\n" "$*" >> "'+str(audit)+'"; fi\n');pm2.chmod(0o700)
    import os
    result=subprocess.run(['node','ops/deploy/reconcile_pm2_runtime.js',str(config)],cwd=ROOT,env={**os.environ,'PATH':str(tmp_path)+':'+os.environ['PATH']},text=True,capture_output=True)
    assert result.returncode==0,result.stderr
    assert audit.read_text()=='delete worker\n'
    assert 'must-not-print' not in result.stdout+result.stderr


def test_rollback_preserves_helper_before_checkout_and_reconciles_before_reload():
    source=(ROOT/'ops/deploy/rollback_env.sh').read_text()
    assert source.index('cp ops/deploy/reconcile_pm2_runtime.js')<source.index('git reset --hard')
    assert source.index('node "$PRE_ROLLBACK_PM2_RECONCILER" "$PM2_CONFIG"')<source.index('pm2 startOrReload "$PM2_CONFIG"')
    deploy=(ROOT/'ops/deploy/deploy_env.sh').read_text()
    assert 'node ops/deploy/reconcile_pm2_runtime.js $PM2_CONFIG' in deploy


@pytest.mark.parametrize("exit_code", [0, 19])
def test_failed_pm2_snapshot_is_fail_closed_and_redacted(tmp_path, exit_code):
    import os
    config=tmp_path/'config.js';config.write_text('module.exports={apps:[{name:"worker",script:"/new/python",interpreter:"none",cwd:"/srv/app"}]}')
    pm2=tmp_path/'pm2';pm2.write_text('#!/bin/sh\nprintf "not-json-secret-credential"\nprintf "private-snapshot-stderr" >&2\nexit '+str(exit_code)+'\n');pm2.chmod(0o700)
    result=subprocess.run(['node','ops/deploy/reconcile_pm2_runtime.js',str(config)],cwd=ROOT,env={**os.environ,'PATH':str(tmp_path)+':'+os.environ['PATH']},text=True,capture_output=True)
    assert result.returncode!=0
    assert 'not-json-secret-credential' not in result.stdout+result.stderr
    assert 'private-snapshot-stderr' not in result.stdout+result.stderr
    assert 'refusing to reload' in result.stderr


def test_failed_delete_prevents_reconciler_success_and_redacts_pm2_output(tmp_path):
    import os
    config=tmp_path/'config.js';config.write_text('module.exports={apps:[{name:"worker",script:"/new/python",interpreter:"none",cwd:"/srv/app"}]}')
    pm2=tmp_path/'pm2'
    pm2.write_text('#!/bin/sh\nif [ "$1" = jlist ]; then printf \'%s\' \'[{"name":"worker","pm2_env":{"pm_exec_path":"/old/celery","exec_interpreter":"none","pm_cwd":"/srv/app"}}]\'; else printf "secret-in-delete-output\\n"; exit 17; fi\n')
    pm2.chmod(0o700)
    result=subprocess.run(['node','ops/deploy/reconcile_pm2_runtime.js',str(config)],cwd=ROOT,env={**os.environ,'PATH':str(tmp_path)+':'+os.environ['PATH']},text=True,capture_output=True)
    assert result.returncode != 0
    assert 'refusing to reload' in result.stderr
    assert 'secret-in-delete-output' not in result.stdout+result.stderr
