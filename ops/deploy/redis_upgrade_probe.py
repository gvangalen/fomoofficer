#!/usr/bin/env python3
"""Private, local-only Redis snapshot/rollback proof. Never prints keys or values.

Run as root on the broker host. Isolated Redis processes use private Unix
sockets and the redis service account; production is never modified by drill.
Only ordinary Redis types are supported. Unknown types fail closed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import pwd
import shutil
import subprocess
import sys
import time

import redis


NEW_BINARY = Path('/opt/fomo-redis/7.2.17/bin/redis-server')
OLD_BINARY = Path('/usr/bin/redis-server')


def canonical_value(client, key, kind):
    if kind == b'string':
        return client.get(key)
    if kind == b'list':
        return client.lrange(key, 0, -1)
    if kind == b'hash':
        return sorted(client.hgetall(key).items())
    if kind == b'set':
        return sorted(client.smembers(key))
    if kind == b'zset':
        return client.zrange(key, 0, -1, withscores=True)
    raise RuntimeError('unsupported_redis_type_requires_review')


def encode(value):
    if isinstance(value, bytes):
        return {'bytes': value.hex()}
    if isinstance(value, (tuple, list)):
        return [encode(v) for v in value]
    return value


def fingerprint(socket=None, port=6379):
    """Keep private key identities and hashes in memory, absolute expiries in ms."""
    result = {}
    for db in range(16):
        client = redis.Redis(unix_socket_path=str(socket), db=db) if socket else redis.Redis(port=port, db=db)
        cursor = 0
        while True:
            cursor, keys = client.scan(cursor, count=500)
            before = time.time() * 1000
            pipe = client.pipeline(transaction=False)
            for key in keys:
                pipe.type(key)
                pipe.pttl(key)
            metadata = pipe.execute()
            values = client.pipeline(transaction=False)
            selected = []
            for index, key in enumerate(keys):
                kind, ttl = metadata[index * 2:index * 2 + 2]
                if kind == b'none' or ttl == -2:
                    continue
                if kind == b'string': values.get(key)
                elif kind == b'list': values.lrange(key, 0, -1)
                elif kind == b'hash': values.hgetall(key)
                elif kind == b'set': values.smembers(key)
                elif kind == b'zset': values.zrange(key, 0, -1, withscores=True)
                else: raise RuntimeError('unsupported_redis_type_requires_review')
                selected.append((key, kind, ttl))
            for (key, kind, ttl), value in zip(selected, values.execute()):
                if kind == b'hash': value = sorted(value.items())
                if kind == b'set': value = sorted(value)
                digest = hashlib.sha256(json.dumps(encode(value), separators=(',', ':')).encode()).hexdigest()
                result[(db, key)] = (kind.decode(), digest, None if ttl == -1 else before + ttl)
            if cursor == 0:
                break
        client.close()
    return result


def compare(expected, actual, tolerance_ms=2500):
    now = time.time() * 1000
    # Expiration is expected, but a surviving extra key or changed queue is not.
    valid = {k: v for k, v in expected.items() if v[2] is None or v[2] > now + tolerance_ms}
    actual_valid = {k: v for k, v in actual.items() if v[2] is None or v[2] > now + tolerance_ms}
    if set(valid) != set(actual_valid):
        raise RuntimeError('key_identity_mismatch')
    for key, old in valid.items():
        new = actual_valid[key]
        if old[:2] != new[:2]:
            raise RuntimeError('key_type_or_value_mismatch')
        if (old[2] is None) != (new[2] is None):
            raise RuntimeError('expiry_presence_mismatch')
        if old[2] is not None and abs(old[2] - new[2]) > tolerance_ms:
            raise RuntimeError('absolute_expiry_mismatch')
    return len(valid)


def flatten_aof(data_dir, destination):
    """Read Redis 7 manifest order; reject RDB bases, unknown or escaping paths."""
    aof_dir = data_dir / 'appendonlydir'
    manifest = aof_dir / 'appendonly.aof.manifest'
    entries = []
    for line in manifest.read_text().splitlines():
        fields = line.split()
        if len(fields) != 6 or fields[0] != 'file' or fields[2] != 'seq' or fields[4] != 'type':
            raise RuntimeError('invalid_aof_manifest')
        name, seq, kind = fields[1], int(fields[3]), fields[5]
        if Path(name).name != name or kind not in {'b', 'i', 'h'}:
            raise RuntimeError('unsafe_aof_manifest_entry')
        if kind != 'h':
            entries.append((kind, seq, aof_dir / name))
    bases = [e for e in entries if e[0] == 'b']
    if len(bases) != 1:
        raise RuntimeError('aof_base_not_unique')
    ordered = bases + sorted((e for e in entries if e[0] == 'i'), key=lambda e: e[1])
    with destination.open('xb') as output:
        for _, _, path in ordered:
            if path.is_symlink() or path.parent != aof_dir:
                raise RuntimeError('unsafe_aof_file')
            with path.open('rb') as source:
                if source.read(5) == b'REDIS':
                    raise RuntimeError('rdb_aof_base_cannot_load_in_redis6')
                source.seek(0)
                shutil.copyfileobj(source, output)
        output.flush()
        os.fsync(output.fileno())


def start_clone(root, name, binary, snapshot=None, aof=None):
    folder = root / name
    folder.mkdir(mode=0o700)
    owner = pwd.getpwnam('redis')
    os.chown(folder, owner.pw_uid, owner.pw_gid)
    for src, dst in ((snapshot, 'dump.rdb'), (aof, 'appendonly.aof')):
        if src:
            shutil.copyfile(src, folder / dst)
            os.chown(folder / dst, owner.pw_uid, owner.pw_gid)
            os.chmod(folder / dst, 0o600)
    socket = folder / 'redis.sock'
    config = folder / 'redis.conf'
    config.write_text('\n'.join([
        'port 0', 'protected-mode yes', f'unixsocket {socket}', 'unixsocketperm 700',
        f'dir {folder}', 'databases 16', 'save ""',
        f'appendonly {"yes" if aof else "no"}', 'aof-use-rdb-preamble no',
        'appendfilename "appendonly.aof"', 'daemonize yes', 'supervised no',
        f'pidfile {folder / "redis.pid"}', f'logfile {folder / "redis.log"}',
    ]) + '\n')
    os.chown(config, owner.pw_uid, owner.pw_gid)
    os.chmod(config, 0o600)
    subprocess.run(['runuser', '-u', 'redis', '--', str(binary), str(config)], check=True,
                   stdout=subprocess.DEVNULL)
    client = redis.Redis(unix_socket_path=str(socket))
    for _ in range(300):
        try:
            if client.ping():
                return folder, socket, client
        except redis.RedisError:
            pass
        time.sleep(0.1)
    raise RuntimeError('isolated_redis_start_failed')


def stop_clone(client):
    try:
        client.shutdown(nosave=True)
    except redis.ConnectionError:
        pass


def wait_rewrite(client):
    for _ in range(1200):
        info = client.info('persistence')
        if not info['aof_rewrite_in_progress'] and not info.get('aof_rewrite_scheduled'):
            if info['aof_last_bgrewrite_status'] != 'ok':
                raise RuntimeError('aof_rewrite_failed')
            return
        time.sleep(0.1)
    raise RuntimeError('aof_rewrite_timeout')


def worker_probe(folder, socket):
    """Use only private clone DB14 and a self-contained arithmetic task."""
    from celery import Celery
    from kombu import Connection
    fixture = redis.Redis(unix_socket_path=str(socket), db=14)
    if fixture.dbsize():
        raise RuntimeError('probe_database_not_empty')
    url = f'redis+socket://{socket}?virtual_host=14'
    module = folder / 'fomo_redis_worker_probe.py'
    module.write_text(
        'from celery import Celery\n'
        f'app=Celery("upgrade_probe",broker={url!r},backend={url!r})\n'
        '@app.task(name="fomo_upgrade_probe.add")\n'
        'def add(a,b): return a+b\n'
    )
    os.chmod(module, 0o600)
    env = {**os.environ, 'PYTHONPATH': str(folder)}
    with (folder / 'worker.log').open('wb') as log:
        worker = subprocess.Popen([
            sys.executable, '-m', 'celery', '-A', 'fomo_redis_worker_probe:app',
            'worker', '--pool=solo', '--concurrency=1', '-Q', 'fomo_upgrade_probe',
            '--without-gossip', '--without-mingle', '--without-heartbeat', '--loglevel=INFO',
        ], cwd=folder, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            for _ in range(150):
                if worker.poll() is not None:
                    raise RuntimeError('probe_worker_exited')
                if ' ready.' in (folder / 'worker.log').read_text(errors='replace'):
                    break
                time.sleep(.2)
            else:
                raise RuntimeError('probe_worker_not_ready')
            app = Celery('upgrade_probe_client', broker=url, backend=url)
            result = app.send_task('fomo_upgrade_probe.add', args=[19, 23], queue='fomo_upgrade_probe')
            if result.get(timeout=15) != 42:
                raise RuntimeError('probe_task_result_invalid')
            app.close()
        finally:
            worker.terminate()
            try:
                worker.wait(timeout=15)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait()
    with Connection(url, transport_options={'visibility_timeout': 1}) as connection:
        queue = connection.SimpleQueue('fomo_upgrade_unacked_probe')
        queue.put({'synthetic': True})
        delivered = queue.get(timeout=5)
        time.sleep(1.2)
        connection.default_channel.qos.restore_visible(interval=1)
        restored = queue.get(timeout=5)
        if restored.payload != {'synthetic': True}:
            raise RuntimeError('unacked_recovery_payload_mismatch')
        restored.ack()
        delivered.ack()
        queue.close()
    # DB14 was empty and is private to the isolated clone, never production.
    fixture.flushdb()
    return {'worker_readiness': 'passed', 'synthetic_task': 'passed', 'unacked_recovery': 'passed'}


def drill(snapshot, destination):
    if os.geteuid() != 0:
        raise RuntimeError('root_required_for_private_clone')
    destination.mkdir(mode=0o700, parents=True, exist_ok=False)
    # Parent is traversable only; data remains 0700 owned by redis.
    os.chmod(destination, 0o711)
    running = []
    try:
        _, old_socket, old = start_clone(destination, 'baseline6', OLD_BINARY, snapshot=snapshot)
        running.append(old)
        baseline = fingerprint(old_socket)
        _, new_socket, new = start_clone(destination, 'candidate7', NEW_BINARY, snapshot=snapshot)
        running.append(new)
        count = compare(baseline, fingerprint(new_socket))
        worker_report = worker_probe(destination / 'candidate7', new_socket)
        # Test ordering, binary values, unacked-like structures and absolute TTL.
        fixture = redis.Redis(unix_socket_path=str(new_socket), db=15)
        prefix = b'__fomo_upgrade_probe__:' + os.urandom(16).hex().encode()
        fixture.rpush(prefix + b'queue', b'first\x00', b'second', b'third')
        fixture.hset(prefix + b'unacked', mapping={b'tag': b'payload'})
        fixture.zadd(prefix + b'index', {b'tag': 123.5})
        fixture.set(prefix + b'expiry', b'value', px=600000)
        expected = fingerprint(new_socket)
        new.config_set('appendonly', 'yes')
        wait_rewrite(new)
        stop_clone(new)
        running.remove(new)
        flattened = destination / 'rollback6.aof'
        flatten_aof(destination / 'candidate7', flattened)
        _, rollback_socket, rollback = start_clone(destination, 'rollback6', OLD_BINARY, aof=flattened)
        running.append(rollback)
        restored = compare(expected, fingerprint(rollback_socket))
        report = {'baseline_keys': count, 'post_upgrade_keys': restored, 'databases': 16,
                  'snapshot_sha256': hashlib.sha256(snapshot.read_bytes()).hexdigest(),
                  **worker_report,
                  'queue_order': 'passed', 'absolute_expiry': 'passed',
                  'redis7_to_redis6_replay': 'passed',
                  'rollback_aof_sha256': hashlib.sha256(flattened.read_bytes()).hexdigest()}
        (destination / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
        os.chmod(destination / 'report.json', 0o600)
        return report
    finally:
        for client in running:
            try:
                stop_clone(client)
            except redis.RedisError:
                pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    print(json.dumps(drill(args.snapshot, args.destination), sort_keys=True))


if __name__ == '__main__':
    main()
