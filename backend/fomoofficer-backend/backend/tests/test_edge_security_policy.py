import importlib.util
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('edge_header_install', ROOT / 'ops/deploy/install_web_security_headers.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


def test_https_header_include_is_idempotent_and_does_not_target_cleartext():
    source = '''server {
    listen 80;
    location / { return 301 https://example.test$request_uri; }
}
server {
    listen 443 ssl;
    listen [::]:443 ssl;
    location / { return 200 "ok"; }
}
'''
    changed = installer.add_https_includes(source)
    assert changed.count('include /etc/nginx/snippets/fomo-security-headers.conf;') == 1
    assert changed.index('include') > changed.index('listen 443 ssl;')
    assert installer.add_https_includes(changed) == changed


def test_network_guard_preview_is_uid_and_tls_port_scoped():
    preview = subprocess.check_output([sys.executable, str(ROOT/'ops/deploy/webpush_egress_guard.py'), '--uid', '1000'], text=True)
    assert 'iptables -I OUTPUT -m owner --uid-owner 1000 -p tcp --dport 443' in preview
    assert 'ip6tables -I OUTPUT -m owner --uid-owner 1000 -p tcp --dport 443' in preview
    assert '127.0.0.0/8' in preview and 'fc00::/7' in preview
    assert '--dport 5432' not in preview and '--dport 6379' not in preview


def test_egress_failure_restores_both_uid_chains_without_touching_other_rules(monkeypatch):
    import pytest
    from types import SimpleNamespace
    spec = importlib.util.spec_from_file_location('egress_guard', ROOT / 'ops/deploy/webpush_egress_guard.py')
    guard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(guard)
    state = {name: {'rules': None, 'hook': False} for name in ['iptables', 'ip6tables']}
    failed = False
    calls = []
    def run(command, **kwargs):
        nonlocal failed
        calls.append(command)
        binary = command[0].replace('-restore', '')
        target = state[binary]
        if command[0].endswith('-restore'):
            if '--version' in command:
                return SimpleNamespace(returncode=0)
            if binary == 'ip6tables' and not failed:
                failed = True
                raise subprocess.CalledProcessError(1, command)
            target['rules'] = [line for line in kwargs['input'].splitlines() if line.startswith('-A ')]
        elif '-S' in command:
            if command[-1] == 'OUTPUT':
                return SimpleNamespace(returncode=0, stdout='-P OUTPUT ACCEPT\n')
            return SimpleNamespace(returncode=0 if target['rules'] is not None else 1,
                                   stdout='\n'.join(target['rules'] or []))
        elif '-C' in command:
            return SimpleNamespace(returncode=0 if target['hook'] else 1)
        elif '-I' in command:
            target['hook'] = True
        elif '-D' in command:
            target['hook'] = False
        elif '-F' in command:
            target['rules'] = []
        elif '-X' in command:
            target['rules'] = None
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr(guard.subprocess, 'run', run)
    hook = ['OUTPUT', '-m', 'owner', '--uid-owner', '1000', '-p', 'tcp', '--dport', '443', '-j', 'FOMO_PUSH_1000']
    with pytest.raises(subprocess.CalledProcessError):
        guard.update_families([('iptables', guard.V4), ('ip6tables', guard.V6)], 'FOMO_PUSH_1000', hook)
    assert state == {name: {'rules': None, 'hook': False} for name in state}
    assert all(not ('-F' in command and 'OUTPUT' in command) for command in calls)
