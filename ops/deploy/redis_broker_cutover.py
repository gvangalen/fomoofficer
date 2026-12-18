#!/usr/bin/env python3
"""Frozen-writer Redis 6 -> 7 -> 6 rollback drill -> 7 cutover.

Run only after every application writer has been stopped and the private
snapshot/worker probe has passed. Does not restart application writers.
Backups contain private production data and remain root-only.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import time

import redis

from redis_upgrade_probe import compare, drill, fingerprint, flatten_aof, start_clone, stop_clone, wait_rewrite

DATA = Path('/var/lib/redis')
CONFIG = Path('/etc/redis/redis.conf')
DROPIN = Path('/etc/systemd/system/redis-server.service.d/zz-fomo-redis-version.conf')
NEW_BINARY = '/opt/fomo-redis/7.2.17/bin/redis-server'
DRILL_ROOT = Path('/var/lib/fomo-redis-drill')


def root_owned(path):
    return path.stat().st_uid == 0


def service(action):
    subprocess.run(['systemctl', action, 'redis-server'], check=True, stdout=subprocess.DEVNULL)


def connect(version):
    for _ in range(300):
        client = redis.Redis()
        try:
            if client.ping() and client.info('server')['redis_version'] == version:
                info = client.info('persistence')
                if (not info.get('loading') and info['aof_enabled'] == 1
                        and info['aof_last_write_status'] == 'ok'):
                    return client
        except redis.RedisError:
            pass
        client.close()
        time.sleep(.2)
    raise RuntimeError('redis_version_or_readiness_failed')


def install_version(version, original_config):
    CONFIG.write_bytes(original_config if version == 6 else original_config.replace(
        b'aof-use-rdb-preamble yes', b'aof-use-rdb-preamble no'))
    if version == 6:
        DROPIN.unlink(missing_ok=True)
    else:
        DROPIN.parent.mkdir(exist_ok=True)
        DROPIN.write_text('[Service]\nType=simple\nExecStart=\n'
                          f'ExecStart={NEW_BINARY} /etc/redis/redis.conf --supervised no --daemonize no\n')
        os.chmod(DROPIN, 0o644)
    subprocess.run(['systemctl', 'daemon-reload'], check=True)
    effective = subprocess.check_output(
        ['systemctl', 'show', 'redis-server', '--property=ExecStart', '--value'], text=True)
    expected = '/usr/bin/redis-server' if version == 6 else NEW_BINARY
    if f'path={expected} ' not in effective:
        raise RuntimeError('systemd_effective_binary_mismatch')


def stage_aof(source):
    owner = pwd.getpwnam('redis')
    DATA.mkdir(mode=0o750)
    os.chown(DATA, owner.pw_uid, owner.pw_gid)
    shutil.copyfile(source, DATA / 'appendonly.aof')
    os.chown(DATA / 'appendonly.aof', owner.pw_uid, owner.pw_gid)
    os.chmod(DATA / 'appendonly.aof', 0o660)


def tree_digest(folder):
    rows = {}
    for path in sorted(folder.rglob('*')):
        if path.is_file():
            rows[str(path.relative_to(folder))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rows


def cutover(backup, proof):
    if os.geteuid() != 0:
        raise RuntimeError('root_required')
    if DROPIN.exists() or backup.exists():
        raise RuntimeError('existing_version_override_or_backup_requires_review')
    if (proof.is_symlink() or not root_owned(proof)
            or proof.stat().st_mode & 0o022):
        raise RuntimeError('proof_file_not_root_owned_private')
    if backup.parent.stat().st_dev != DATA.parent.stat().st_dev:
        raise RuntimeError('backup_must_share_redis_filesystem')
    required = sum(p.stat().st_size for p in DATA.rglob('*') if p.is_file()) * 8
    if shutil.disk_usage(backup.parent).free < max(required, 1024 ** 3):
        raise RuntimeError('insufficient_backup_disk_space')
    DRILL_ROOT.mkdir(mode=0o711, parents=True, exist_ok=True)
    if DRILL_ROOT.is_symlink() or not root_owned(DRILL_ROOT):
        raise RuntimeError('unsafe_drill_parent')
    report = json.loads(proof.read_text())
    for gate in ['redis7_to_redis6_replay', 'synthetic_task', 'unacked_recovery', 'worker_readiness']:
        if report.get(gate) != 'passed':
            raise RuntimeError('private_probe_not_passed')
    original_config = CONFIG.read_bytes()
    if original_config.count(b'aof-use-rdb-preamble yes') != 1:
        raise RuntimeError('unexpected_persistence_config')
    live = connect('6.0.16')
    if any(str(c['id']) != str(live.client_id()) for c in live.client_list()):
        raise RuntimeError('redis_clients_still_connected_stop_all_writers')
    fixture_check = redis.Redis(db=15)
    occupied = fixture_check.dbsize()
    fixture_check.close()
    if occupied:
        raise RuntimeError('synthetic_probe_database_not_empty')
    before = fingerprint()
    time.sleep(2)
    compare(before, fingerprint())
    backup.mkdir(mode=0o700, parents=True)
    shutil.copy2(CONFIG, backup / 'redis6.conf')
    shutil.copytree('/etc/systemd/system/redis-server.service.d', backup / 'systemd-dropins')
    subprocess.run(['systemctl', 'cat', 'redis-server'], check=True,
                   stdout=(backup / 'systemd-unit.txt').open('wb'))
    live.save()
    frozen_snapshot = backup / 'frozen-probe.rdb'
    shutil.copyfile(DATA / 'dump.rdb', frozen_snapshot)
    final_proof = drill(frozen_snapshot, DRILL_ROOT / ('frozen-' + os.urandom(6).hex()))
    if final_proof['snapshot_sha256'] != hashlib.sha256(frozen_snapshot.read_bytes()).hexdigest():
        raise RuntimeError('frozen_probe_snapshot_mismatch')
    if any(str(c['id']) != str(live.client_id()) for c in live.client_list()):
        raise RuntimeError('writer_reconnected_during_frozen_probe')
    compare(before, fingerprint())
    live.close()
    try:
        service('stop')
        shutil.copytree(DATA, backup / 'immutable-redis6-data')
        initial_hashes = tree_digest(backup / 'immutable-redis6-data')
    except Exception:
        service('start')
        raise
    (backup / 'immutable-checksums.json').write_text(json.dumps(initial_hashes, indent=2))
    switched = False
    try:
        install_version(7, original_config)
        service('start')
        live = connect('7.2.17')
        count = compare(before, fingerprint())
        fixture = redis.Redis(db=15)
        prefix = '__fomo_cutover_probe__:' + os.urandom(16).hex()
        keys = [prefix + suffix for suffix in [':list', ':hash', ':zset', ':ttl']]
        fixture.rpush(keys[0], b'first\x00', b'second', b'third')
        fixture.hset(keys[1], mapping={b'tag': b'synthetic'})
        fixture.zadd(keys[2], {b'tag': 123.5})
        fixture.set(keys[3], b'synthetic', px=600000)
        fixture.close()
        expected = fingerprint()
        live.config_set('aof-use-rdb-preamble', 'no')
        live.bgrewriteaof()
        wait_rewrite(live)
        if live.info('persistence')['aof_last_write_status'] != 'ok':
            raise RuntimeError('aof_write_not_ok')
        live.close()
        service('stop')
        flattened = backup / 'post-redis7-plain.aof'
        flatten_aof(DATA, flattened)
        # Actual isolated Redis6 load of final frozen production state.
        clone_root = DRILL_ROOT / ('final-' + os.urandom(6).hex())
        clone_root.mkdir(mode=0o711)
        _, socket, clone = start_clone(clone_root, 'rollback', Path('/usr/bin/redis-server'), aof=flattened)
        try:
            compare(expected, fingerprint(socket))
        finally:
            stop_clone(clone)
        os.rename(DATA, backup / 'post-redis7-data')
        stage_aof(flattened)
        install_version(6, original_config)
        service('start')
        live = connect('6.0.16')
        restored = compare(expected, fingerprint())
        fixture = redis.Redis(db=15)
        if fixture.dbsize() != 4:
            raise RuntimeError('unexpected_probe_key_count')
        fixture.delete(*keys)
        fixture.close()
        compare(before, fingerprint())
        live.config_set('aof-use-rdb-preamble', 'no')
        live.bgrewriteaof()
        wait_rewrite(live)
        live.close()
        service('stop')
        os.rename(DATA, backup / 'tested-redis6-rollback-data')
        stage_aof(backup / 'tested-redis6-rollback-data' / 'appendonly.aof')
        install_version(7, original_config)
        service('start')
        live = connect('7.2.17')
        final_count = compare(before, fingerprint())
        live.config_set('aof-use-rdb-preamble', 'no')
        live.bgrewriteaof()
        wait_rewrite(live)
        live.close()
        if tree_digest(backup / 'immutable-redis6-data') != initial_hashes:
            raise RuntimeError('immutable_backup_changed')
        switched = True
        result = {'version': '7.2.17', 'initial_keys': count, 'rollback_keys': restored,
                  'final_keys': final_count, 'production_redis6_rollback': 'passed',
                  'all_16_databases': 'passed', 'queue_order_and_values': 'passed',
                  'absolute_expiry': 'passed', 'exact_probe_cleanup': 'passed',
                  'immutable_backup': 'passed', 'application_writers': 'still_stopped'}
        (backup / 'cutover-report.json').write_text(json.dumps(result, indent=2) + '\n')
        return result
    finally:
        if not switched:
            # Writers were never resumed: restoring the frozen baseline cannot
            # drop application writes. Keep failed Redis7 artifacts for recovery.
            service('stop')
            if DATA.exists():
                os.rename(DATA, backup / ('failed-data-' + os.urandom(4).hex()))
            shutil.copytree(backup / 'immutable-redis6-data', DATA)
            owner = pwd.getpwnam('redis')
            for path in [DATA, *DATA.rglob('*')]:
                os.chown(path, owner.pw_uid, owner.pw_gid)
            install_version(6, original_config)
            service('start')
            live = connect('6.0.16')
            compare(before, fingerprint())
            live.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--backup', required=True, type=Path)
    parser.add_argument('--passed-proof', required=True, type=Path)
    arguments = parser.parse_args()
    print(json.dumps(cutover(arguments.backup, arguments.passed_proof), sort_keys=True))
