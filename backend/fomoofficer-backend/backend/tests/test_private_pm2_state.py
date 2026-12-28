"""Synthetic Operations privacy checks; never read deployed PM2/QA state."""
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[4]
HELPER = ROOT / 'ops/deploy/private_pm2_state.sh'
BIND = ROOT / 'ops/deploy/bind_read_coach_qa_canary.sh'


def shell(body, tmp_path):
    return subprocess.run(['bash', '-c', f'set -e; source "{HELPER}"; {body}'],
        env={'PATH': os.environ['PATH'], 'HOME': str(tmp_path),
             'PM2_HOME': str(tmp_path / 'pm2')}, capture_output=True, text=True)


def test_probe_private_cleanup_and_saved_state_rotation(tmp_path):
    p = tmp_path / 'pm2'; p.mkdir(mode=0o755)
    (p / 'dump.pm2').write_text('old-private-binding')
    (p / 'dump.pm2').chmod(0o644)
    result = shell('''
    pm2() {
      if [[ "$1" == jlist ]]; then printf '%s' '[{"private":"synthetic-only"}]';
      else
        [[ ! -f "$PM2_HOME/dump.pm2" ]] || cp "$PM2_HOME/dump.pm2" "$PM2_HOME/dump.pm2.bak"
        printf '%s' 'closed-binding' > "$PM2_HOME/dump.pm2"
      fi
    }
    init_private_pm2_probes
    trap cleanup_private_pm2_probes EXIT
    private_pm2_inventory
    python3 - "$PM2_PROBE_DIR" "$PM2_INVENTORY_FILE" <<'CHECK'
import os, stat, sys
assert stat.S_IMODE(os.stat(sys.argv[1]).st_mode) == 0o700
assert stat.S_IMODE(os.stat(sys.argv[2]).st_mode) == 0o600
CHECK
    printf '%s' "$PM2_PROBE_DIR"
    save_private_pm2_state
    ''', tmp_path)
    assert result.returncode == 0, result.stderr
    assert not Path(result.stdout).exists()
    assert 'synthetic-only' not in result.stdout + result.stderr
    assert (p / 'dump.pm2.bak').read_text() == 'closed-binding'
    assert p.stat().st_mode & 0o777 == 0o700
    for name in ['dump.pm2', 'dump.pm2.bak']:
        assert (p / name).stat().st_mode & 0o777 == 0o600


def test_state_rejects_symlink_and_hardlink(tmp_path):
    p = tmp_path / 'pm2'; p.mkdir()
    other = tmp_path / 'other'; other.write_text('unchanged')
    target = p / 'dump.pm2'; target.symlink_to(other)
    assert shell('prepare_private_pm2_state', tmp_path).returncode != 0
    target.unlink(); os.link(other, target)
    assert shell('prepare_private_pm2_state', tmp_path).returncode != 0
    assert other.read_text() == 'unchanged'
    target.unlink(); p.rmdir(); p.symlink_to(tmp_path)
    assert shell('prepare_private_pm2_state', tmp_path).returncode != 0


def test_xtrace_cannot_reveal_synthetic_owner(tmp_path):
    envfile = tmp_path / 'env'; envfile.write_text('set -x\nexport FINN_QA_USER_ID=123456789\n')
    command = f'''set -x
set +x
source "{envfile}" >/dev/null 2>&1
set +x
APP_ENV=production
source "{BIND}" 1
[[ "$FINN_READ_COACH_CANARY_ENABLED" == 1 ]]
[[ "$FINN_READ_COACH_CANARY_OWNER_IDS" == 123456789 ]]
'''
    result = subprocess.run(['bash', '-c', command], capture_output=True, text=True)
    assert result.returncode == 0
    assert '123456789' not in result.stdout + result.stderr
    # Helper also protects callers which have not disabled tracing themselves.
    result = subprocess.run(['bash', '-xc', f'source "{BIND}" 1'],
        env={'PATH': os.environ['PATH'], 'APP_ENV': 'production', 'FINN_QA_USER_ID': '123456789'},
        capture_output=True, text=True)
    assert result.returncode == 0
    assert '123456789' not in result.stdout + result.stderr


def test_deploy_and_rollback_have_no_fixed_raw_pm2_dump():
    for name in ['deploy_env.sh', 'rollback_env.sh']:
        text = (ROOT / 'ops/deploy' / name).read_text()
        assert 'pm2 jlist >/tmp/' not in text
        assert 'save_private_pm2_state' in text
        assert 'source ' in text and '>/dev/null 2>&1' in text
        assert 'cleanup_private_pm2_probes' in text
