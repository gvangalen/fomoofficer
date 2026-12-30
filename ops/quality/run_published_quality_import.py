#!/usr/bin/env python3
"""One fixed, owner-initiated default-deployment import; no arbitrary inputs."""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import tempfile
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
REPO = 'gvangalen/fomoofficer'
OWNER = 'gvangalen'
MARKER = 'ops/quality/published-import-20261230.plan'
PLAN = ('cfo-quality-published-qa-20261230-v1\n'
        '114ede0019f3234d90837d17362ffde9fec83fa9 e998301380298531156cd216a4d465c601fb67bc8a08427b4854c4ddb7b912cb\n'
        '9972afe3b01c2a8407c6a572c1c04ed7423e0ed5 65583249310bcd6feb58e171f05d8138867332cc05da7f78fb2ab9b894006c21\n')
REPORTS = (
    ('114ede', '02dbbfb65dabedcd73c8bf35a67fa76a34fc9be5',
     'docs/operations/cfo-plan-score-context-20261228/live12-sanitized-verdict.md',
     'e998301380298531156cd216a4d465c601fb67bc8a08427b4854c4ddb7b912cb',
     'fda13ea39b17e7ca9e2fd3e143e3b08e716033d3a180e239c84c4e9246544fc0'),
    ('9972afe', 'fad211df0330d9cf0613a2efb17a6524de1c9464',
     'docs/operations/cfo-entity-context-20261229/independent-live12-verdict.md',
     '65583249310bcd6feb58e171f05d8138867332cc05da7f78fb2ab9b894006c21',
     '4df1c624fd1e8de5bd0ca431d153845d7d2e0420082a35a8359c6ecf35d94490'),
)
SHA = re.compile(r'[a-f0-9]{40}')


class Rejected(Exception):
    pass


def command(args, **kwargs):
    return subprocess.run(args, cwd=ROOT, check=True, capture_output=True,
                          timeout=kwargs.pop('timeout', 30), **kwargs).stdout


def github(path):
    token = os.environ.get('GITHUB_TOKEN', '')
    if not token:
        raise Rejected('QUALITY_OPS_GITHUB_UNAVAILABLE')
    req = Request('https://api.github.com/repos/' + REPO + path, headers={
        'Accept': 'application/vnd.github+json', 'Authorization': 'Bearer ' + token,
        'X-GitHub-Api-Version': '2022-11-28'})
    with urlopen(req, timeout=15) as response:
        result = json.load(response)
    if not isinstance(result, dict):
        raise Rejected('QUALITY_OPS_GITHUB_SHAPE')
    return result


def owner_run(run, sha, path, event):
    return (run.get('head_sha') == sha and run.get('head_branch') == 'main'
            and run.get('path') == path and run.get('event') == event
            and run.get('status') == 'completed' and run.get('conclusion') == 'success'
            and (run.get('head_repository') or {}).get('full_name') == REPO
            and (run.get('actor') or {}).get('login') == OWNER
            and (run.get('triggering_actor') or {}).get('login') == OWNER)


def eligible_marker(sha):
    if command(['git', 'rev-parse', 'HEAD']).decode().strip() != sha:
        raise Rejected('QUALITY_OPS_CHECKOUT_MISMATCH')
    # Only the commit introducing/changing this one literal reviewed plan can run.
    changed = command(['git', 'diff', '--name-only', sha + '^1', sha, '--', MARKER]).decode().splitlines()
    if MARKER not in changed:
        return False
    if (ROOT / MARKER).read_text() != PLAN:
        raise Rejected('QUALITY_OPS_PLAN_MISMATCH')
    return True


def verify_release(event):
    if os.environ.get('GITHUB_REPOSITORY') != REPO or os.environ.get('GITHUB_EVENT_NAME') != 'workflow_run':
        raise Rejected('QUALITY_OPS_CONTEXT_INVALID')
    run = event.get('workflow_run', {})
    sha = run.get('head_sha', '')
    if not SHA.fullmatch(sha) or not owner_run(run, sha, '.github/workflows/deploy.yml', 'workflow_run'):
        raise Rejected('QUALITY_OPS_DEPLOY_UNTRUSTED')
    if not eligible_marker(sha):
        return None
    if github('/git/ref/heads/main').get('object', {}).get('sha') != sha:
        raise Rejected('QUALITY_OPS_MAIN_MOVED')
    # Verify live API records, not just the completion event payload.
    actual = github('/actions/runs/' + str(int(run['id'])))
    if not owner_run(actual, sha, '.github/workflows/deploy.yml', 'workflow_run'):
        raise Rejected('QUALITY_OPS_DEPLOY_UNVERIFIED')
    deploys = github('/actions/workflows/deploy.yml/runs?branch=main&per_page=100').get('workflow_runs', [])
    if not deploys or deploys[0].get('id') != run['id']:
        raise Rejected('QUALITY_OPS_NEWER_DEPLOY')
    cis = github('/actions/workflows/ci.yml/runs?branch=main&event=push&head_sha=' + sha + '&per_page=100').get('workflow_runs', [])
    if not cis or not owner_run(cis[0], sha, '.github/workflows/ci.yml', 'push'):
        raise Rejected('QUALITY_OPS_CI_UNVERIFIED')
    for url in ('https://fomoofficer.com/api/health', 'https://fomoofficer.com/build-info.json'):
        with urlopen(url, timeout=15) as response:
            if response.status != 200:
                raise Rejected('QUALITY_OPS_PUBLIC_UNAVAILABLE')
            value = json.load(response)
        build = value.get('build', {}) if url.endswith('/api/health') else value
        if build.get('commit_sha') != sha:
            raise Rejected('QUALITY_OPS_PUBLIC_MISMATCH')
        if url.endswith('/api/health') and (value.get('status') != 'ok' or value.get('app_env') != 'production'):
            raise Rejected('QUALITY_OPS_PUBLIC_UNHEALTHY')
    return sha


def make_bundle(directory):
    directory.chmod(0o700)
    for stem, commit, path, report_digest, manifest_digest in REPORTS:
        command(['git', 'fetch', '--no-tags', 'origin', commit], timeout=60)
        report = command(['git', 'show', commit + ':' + path])
        manifest = command(['git', 'show', '0f45863f450199eedbe44e1e9cda4f9dce40abac:docs/operations/cfo-quality-admin-20261230/manifests/qa-live12-' + stem + '.json'])
        for name, payload, expected in (
                ('qa-live12-' + stem + '.report.md', report, report_digest),
                ('qa-live12-' + stem + '.json', manifest, manifest_digest)):
            if not 0 < len(payload) <= 256000 or hashlib.sha256(payload).hexdigest() != expected:
                raise Rejected('QUALITY_OPS_PUBLISHED_DIGEST_MISMATCH')
            with os.fdopen(os.open(directory / name, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as stream:
                stream.write(payload)


EXPECTED_AGGREGATE = {'batches': 2, 'questions': 24, 'cases': 24, 'stage_pass': 95,
                      'stage_fail': 1, 'stage_unknown': 0, 'stage_not_applicable': 0,
                      'fully_assessed_questions': 24, 'all_four_pass_questions': 23}


def validate_receipt(raw, sha):
    value = json.loads(raw)
    expected = {'schema_version', 'expected_release', 'mode', 'validated_batches',
                'imported', 'already_imported', 'aggregate', 'commit_verified'}
    if (not isinstance(value, dict) or set(value) != expected
            or value['schema_version'] != 'cfo_quality_published_import_receipt.v1'
            or value['expected_release'] != sha or value['mode'] != 'import'
            or type(value['validated_batches']) is not int or value['validated_batches'] != 2
            or value['commit_verified'] is not True
            or any(type(value[k]) is not int or not 0 <= value[k] <= 2 for k in ('imported', 'already_imported'))
            or value['imported'] + value['already_imported'] != 2
            or not isinstance(value['aggregate'], dict) or value['aggregate'] != EXPECTED_AGGREGATE
            or any(type(v) is not int for v in value['aggregate'].values())):
        raise Rejected('QUALITY_OPS_RECEIPT_INVALID')
    return value


REMOTE = r'''
set -euo pipefail
set +x
readonly CFO_HISTORY_EXPECTED_SHA="$1" CFO_HISTORY_BUNDLE="$2"
cd /home/ubuntu/fomoofficer
test "$(git rev-parse HEAD)" = "$CFO_HISTORY_EXPECTED_SHA"
test "$(cat /home/ubuntu/ops/deploy/LAST_GOOD_COMMIT)" = "$CFO_HISTORY_EXPECTED_SHA"
# Check the established private settings interface without printing any values.
python3.11 - <<'CHECK_PRIVATE_SETTINGS'
import os, stat
from pathlib import Path
p = Path('/home/ubuntu/.secrets/trading.env')
for parent in reversed(p.parents):
    s = parent.lstat()
    assert stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode)
    assert s.st_uid in (0, os.geteuid()) and not stat.S_IMODE(s.st_mode) & 0o022
s = p.lstat()
assert stat.S_ISREG(s.st_mode) and not stat.S_ISLNK(s.st_mode)
assert s.st_uid == os.geteuid() and s.st_nlink == 1
assert stat.S_IMODE(s.st_mode) in (0o400, 0o600)
CHECK_PRIVATE_SETTINGS
set -a
source /home/ubuntu/.secrets/trading.env >/dev/null 2>&1
set +a
set +x
export APP_ENV=production PYTHONNOUSERSITE=1
unset PYTHONHOME PYTHONPATH
BACKEND_RUNTIME_REQUIRE_EXISTING=1 source ops/deploy/prepare_backend_runtime.sh /home/ubuntu/fomoofficer production >/dev/null 2>&1
cd /home/ubuntu/fomoofficer
test "$(git rev-parse HEAD)" = "$CFO_HISTORY_EXPECTED_SHA"
test "$(cat /home/ubuntu/ops/deploy/LAST_GOOD_COMMIT)" = "$CFO_HISTORY_EXPECTED_SHA"
"$BACKEND_PYTHON_BIN" ops/quality/import_published_cfo_reviews.py --bundle-dir "$CFO_HISTORY_BUNDLE" --expected-release "$CFO_HISTORY_EXPECTED_SHA"
'''


def execute(event):
    sha = verify_release(event)
    if not sha:
        print('Fixed historical import plan unchanged; no action.')
        return
    host = os.environ.get('IMPORT_HOST', '')
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]{0,252}', host):
            raise Rejected('QUALITY_OPS_HOST_INVALID') from None
    for name in ('IMPORT_SSH_KEY', 'IMPORT_KNOWN_HOSTS'):
        if not os.environ.get(name):
            raise Rejected('QUALITY_OPS_SSH_UNAVAILABLE')
    with tempfile.TemporaryDirectory(prefix='cfo-quality-ops-', dir=os.environ['RUNNER_TEMP']) as temp:
        private = Path(temp); private.chmod(0o700)
        key = private / 'key'; known = private / 'known_hosts'
        for path, name in ((key, 'IMPORT_SSH_KEY'), (known, 'IMPORT_KNOWN_HOSTS')):
            path.write_text(os.environ[name]); path.chmod(0o600)
        command(['ssh-keygen', '-F', host, '-f', str(known)])
        options = ['-i', str(key), '-o', 'IdentitiesOnly=yes', '-o', 'BatchMode=yes',
                   '-o', 'StrictHostKeyChecking=yes', '-o', 'UserKnownHostsFile=' + str(known),
                   '-o', 'ConnectTimeout=15']
        ssh = ['ssh', *options, 'ubuntu@' + host]
        local = private / 'bundle'; local.mkdir(mode=0o700); make_bundle(local)
        remote = None
        try:
            remote = command([*ssh, 'umask 077; test ! -L "$HOME/.cfo-quality-imports"; mkdir -p "$HOME/.cfo-quality-imports"; chmod 700 "$HOME/.cfo-quality-imports"; mktemp -d "$HOME/.cfo-quality-imports/bundle.XXXXXXXXXX"']).decode().strip()
            if not re.fullmatch(r'/home/ubuntu/\.cfo-quality-imports/bundle\.[A-Za-z0-9]{10}', remote):
                raise Rejected('QUALITY_OPS_REMOTE_BUNDLE_INVALID')
            for path in sorted(local.iterdir()):
                command(['scp', *options, str(path), 'ubuntu@' + host + ':' + remote + '/' + path.name])
            # Final trusted Actions/main/public check immediately before transaction.
            if verify_release(event) != sha:
                raise Rejected('QUALITY_OPS_RELEASE_CHANGED')
            raw = command([*ssh, 'bash -s -- ' + shlex.quote(sha) + ' ' + shlex.quote(remote)],
                          input=REMOTE.encode(), timeout=90)
            receipt = validate_receipt(raw, sha)
            target = Path(os.environ['RUNNER_TEMP']) / 'cfo-quality-published-import-receipt.json'
            target.write_text(json.dumps(receipt, sort_keys=True) + '\n'); target.chmod(0o600)
            print('Fixed historical QA import committed and aggregate receipt saved.')
        finally:
            if remote and re.fullmatch(r'/home/ubuntu/\.cfo-quality-imports/bundle\.[A-Za-z0-9]{10}', remote):
                # Exact private bundle only; no recursive removal outside this path.
                command([*ssh, 'rm -f -- ' + ' '.join(shlex.quote(remote + '/' + p.name) for p in sorted(local.iterdir())) + '; rmdir -- ' + shlex.quote(remote)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--preflight', action='store_true')
    args = parser.parse_args()
    try:
        event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
        if args.preflight:
            eligible = verify_release(event) is not None
            with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
                stream.write('eligible=' + str(eligible).lower() + '\n')
        else:
            execute(event)
        return 0
    except Rejected as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except Exception:
        print('QUALITY_OPS_EXECUTION_FAILED', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
