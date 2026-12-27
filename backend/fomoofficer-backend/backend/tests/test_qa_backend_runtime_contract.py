"""Exercise the protected QA launch/runtime boundaries without any fixture/network."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import textwrap
import venv

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
WORKFLOW = ROOT / '.github/workflows/finn-production-qa.yml'
SELECTOR = ROOT / 'ops/qa/select_backend_runtime.sh'


def _environment():
    # Never include unrelated shell credentials in subprocess diagnostics.
    return {"PATH": os.environ["PATH"], "LC_ALL": "C",
            "BACKEND_BASE_PYTHON_BIN": sys.executable}


def _runtime_root(tmp_path):
    root = tmp_path / 'checkout'
    requirements = root / 'backend/fomoofficer-backend/backend/requirements.txt'
    requirements.parent.mkdir(parents=True)
    requirements.write_text('# synthetic selector fixture: no dependencies installed\n')
    helper = root / 'ops/deploy/prepare_backend_runtime.sh'
    helper.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / 'ops/deploy/prepare_backend_runtime.sh', helper)
    digest = hashlib.sha256(requirements.read_bytes()).hexdigest()
    runtime = root / '.venvs' / ('backend-production-' + digest[:16])
    return root, runtime, digest


def test_selects_existing_isolated_runtime_and_never_uses_global_python(tmp_path):
    root, runtime, digest = _runtime_root(tmp_path)
    venv.EnvBuilder(with_pip=False).create(runtime)
    (runtime / '.requirements.sha256').write_text(digest + '\n')
    selected = subprocess.run(['bash', str(SELECTOR), str(root)], env=_environment(),
                              capture_output=True, text=True, check=True).stdout.strip()
    assert selected == str(runtime / 'bin/python')
    proof = subprocess.run([selected, '-c',
        'import json,sys,site;print(json.dumps([sys.prefix!=sys.base_prefix,site.ENABLE_USER_SITE]))'],
        env=_environment(), capture_output=True, text=True, check=True)
    assert json.loads(proof.stdout) == [True, False]


@pytest.mark.parametrize('state', ['missing', 'incomplete', 'wrong_marker'])
def test_missing_or_incomplete_runtime_refuses_without_installing(tmp_path, state):
    root, runtime, digest = _runtime_root(tmp_path)
    if state != 'missing':
        (runtime / 'bin').mkdir(parents=True)
        executable = runtime / 'bin/python'
        executable.write_text('#!/bin/sh\nexit 91\n')
        executable.chmod(0o700)
    if state == 'wrong_marker':
        (runtime / '.requirements.sha256').write_text('0' * 64 + '\n')
    before = sorted(str(p.relative_to(root)) for p in root.rglob('*'))
    result = subprocess.run(['bash', str(SELECTOR), str(root)], env=_environment(),
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert result.stdout == ''
    assert result.stderr.strip() == 'qa_complete_backend_runtime_unavailable'
    assert sorted(str(p.relative_to(root)) for p in root.rglob('*')) == before


def _supervisor_case():
    workflow = yaml.safe_load(WORKFLOW.read_text())
    bodies = [step['run'] for job in workflow['jobs'].values() for step in job.get('steps', [])
              if 'case "$state" in' in step.get('run', '')]
    assert len(bodies) == 1
    body = bodies[0]
    start = body.index('case "$state" in')
    end = re.search(r'(?m)^\s*esac\s*$', body[start:]).end()
    return body[start:start+end]


@pytest.mark.parametrize('profile', ['profile_strategy_repair_journey', 'read_coach_canary',
                                     'manual_trade_temporary_matrix'])
@pytest.mark.parametrize('state', ['complete', 'interrupted'])
def test_one_shot_supervisor_never_resumes_even_when_report_incomplete(tmp_path, profile, state):
    calls = tmp_path / 'calls'
    body = _supervisor_case()
    script = '''set -euo pipefail
ssh_opts=(--synthetic-option); QA_HOST=unused; remote_state_dir=/unused; remote_report=/unused/report
completed=0; restarted=0
ssh() {
  case "$*" in
    *runner.lock_status*) printf 'lock\\n' >> "$CALLS";;
    *report.get*) printf 'report_read\\n' >> "$CALLS"; printf true;;
    *nohup*) printf 'RESTART\\n' >> "$CALLS";;
  esac
}
for _ in once; do
''' + body + '\ndone\nprintf "%s %s\\n" "$completed" "$restarted"\n'
    env = _environment(); env.update(QA_PROFILE=profile, state=state, CALLS=str(calls))
    result = subprocess.run(['bash', '-c', script], env=env, capture_output=True, text=True, check=True)
    assert result.stdout.strip() == ('1 0' if state == 'complete' else '0 0')
    assert (calls.read_text() if calls.exists() else '') == ('lock\n' if state == 'complete' else '')


def test_supervisor_control_still_resumes_legacy_incomplete_matrix(tmp_path):
    body = _supervisor_case()
    # This control proves the exercised case is real, rather than an empty parse.
    script = '''set -euo pipefail
ssh_opts=(--synthetic-option); QA_HOST=unused; remote_state_dir=/unused; remote_report=/unused/report
QA_PROFILE=targeted_regression; state=complete; completed=0; restarted=0
(exit 0) &
wait
ssh() { case "$*" in *report.get*) printf true;; esac; }
for _ in once; do
''' + body + '\ndone\nprintf "%s\\n" "$restarted"\n'
    result = subprocess.run(['bash', '-c', script], env=_environment(), capture_output=True, text=True, check=True)
    assert result.stdout.strip() == '1'


@pytest.mark.parametrize('profile,expected_resume', [('profile_strategy_repair_journey', False),
    ('read_coach_canary', False), ('targeted_regression', True)])
def test_first_launch_uses_selected_interpreter_and_one_shot_argv(tmp_path, profile, expected_resume):
    raw = WORKFLOW.read_text()
    start = raw.index('          if [[ $(printf', raw.index('cat > "$state_dir/run.sh"'))
    end = raw.index('          fi\n', start) + len('          fi\n')
    block = textwrap.dedent(raw[start:end])
    called = tmp_path / 'called.json'
    selected = tmp_path / 'selected-python'
    selected.write_text('#!' + sys.executable + '\nimport json,os,sys\n'
                        'open(os.environ["CALLED"],"w").write(json.dumps(sys.argv[1:]))\n')
    selected.chmod(0o700)
    generator = 'set -euo pipefail\nrunner_args=(--profile "$qa_profile")\ncat <<RUNNER\n' + block + '\nwait\nRUNNER\n'
    env = _environment(); env.update(qa_profile=profile, qa_python_bin=str(selected),
        runner_path='/unused/runner.py', state_dir=str(tmp_path), CALLED=str(called))
    generated = subprocess.run(['bash', '-c', generator], env=env, capture_output=True, text=True, check=True).stdout
    subprocess.run(['bash', '-c', generated], env=env, capture_output=True, text=True, check=True)
    args = json.loads(called.read_text())
    assert args[:3] == ['/unused/runner.py', '--profile', profile]
    assert ('--resume' in args) is expected_resume


def _source_guard():
    raw = WORKFLOW.read_text()
    start = raw.index('          git diff --quiet && git diff --cached --quiet')
    end = raw.index('          unset qa_untracked_imports qa_import_specs', start)
    return textwrap.dedent(raw[start:end + len('          unset qa_untracked_imports qa_import_specs')])


def _git_fixture(tmp_path):
    root = tmp_path / 'repo'
    root.mkdir()
    subprocess.run(['git', 'init', '-q', str(root)], check=True, capture_output=True)
    (root / '.gitignore').write_text('.venvs/\n__pycache__/\nignored.py\n')
    tracked = root / 'backend/fomoofficer-backend/backend/__init__.py'
    tracked.parent.mkdir(parents=True)
    tracked.write_text('# synthetic tracked source\n')
    subprocess.run(['git', '-C', str(root), 'add', '.'], check=True, capture_output=True)
    subprocess.run(['git', '-C', str(root), '-c', 'user.name=QA',
                    '-c', 'user.email=qa@example.com', 'commit', '-qm', 'fixture'],
                   check=True, capture_output=True)
    return root


@pytest.mark.parametrize('path', [
    'backend/fomoofficer-backend/shadow.py',
    'backend/fomoofficer-backend/ignored.py',
    'backend/fomoofficer-backend/backend/extra.pyc',
    'backend/fomoofficer-backend/backend/native.so',
    'ops/qa/extra.sh', 'ops/deploy/extra.py', 'sitecustomize.py',
    'sitecustomize.pyc', 'ops/qa/native.so',
    'backend/fomoofficer-backend/backend/__pycache__/extra.py',
    'backend/fomoofficer-backend/backend/__pycache__/extra.pyc',
    'backend/fomoofficer-backend/backend/__pycache__/native.so',
])
def test_source_guard_refuses_extra_import_or_helper_code_before_secrets(tmp_path, path):
    root = _git_fixture(tmp_path)
    extra = root / path; extra.parent.mkdir(parents=True, exist_ok=True)
    extra.write_text('synthetic untrusted code\n')
    script = 'fail_preflight() { printf "%s\\n" "$1"; exit 59; };\n' + _source_guard()
    result = subprocess.run(['bash', '-c', script], cwd=root, env=_environment(),
                            capture_output=True, text=True)
    assert result.returncode == 59
    assert result.stdout.strip() == 'qa_untracked_import_source'
    assert path not in result.stdout + result.stderr
    raw = WORKFLOW.read_text()
    assert raw.index('unset qa_untracked_imports qa_import_specs') < raw.index('source "$HOME/.secrets/trading.env"')


def test_source_guard_allows_selected_runtime_and_regular_generated_pycache(tmp_path):
    root = _git_fixture(tmp_path)
    for path in ('.venvs/expected/lib/runtime.py',
                 'backend/fomoofficer-backend/backend/__pycache__/__init__.cpython-311.pyc'):
        extra = root / path; extra.parent.mkdir(parents=True, exist_ok=True); extra.write_text('synthetic cache\n')
    script = 'fail_preflight() { printf "%s\\n" "$1"; exit 59; };\n' + _source_guard()
    result = subprocess.run(['bash', '-c', script], cwd=root, env=_environment(),
                            capture_output=True, text=True)
    assert result.returncode == 0
    assert result.stdout == ''
