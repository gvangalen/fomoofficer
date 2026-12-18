"""Fault injection against the real cutover filesystem transitions.

Only service/Redis/root privileges are simulated; snapshots, copying,
renaming, staging and restoration operate on temporary directories.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'ops/deploy'))
spec = importlib.util.spec_from_file_location('redis_broker_cutover', ROOT / 'ops/deploy/redis_broker_cutover.py')
cutover = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cutover)


@pytest.mark.parametrize('fault', [None, ('stop', 1), ('stop', 2), ('stop', 3),
                                  ('start', 1), ('start', 2), ('start', 3),
                                  ('install', 1), ('install', 2), ('install', 3),
                                  ('rename', 1), ('rename', 2), ('copytree', 2)])
def test_cutover_success_and_every_switch_failure_restore_stopped_writer_baseline(tmp_path, monkeypatch, fault):
    data = tmp_path / 'redis'
    data.mkdir()
    (data / 'appendonly.aof').write_bytes(b'original-queue-state')
    (data / 'dump.rdb').write_bytes(b'original-rdb')
    config = tmp_path / 'redis.conf'
    config.write_text('aof-use-rdb-preamble yes\n')
    proof = tmp_path / 'proof.json'
    proof.write_text(json.dumps({k: 'passed' for k in [
        'redis7_to_redis6_replay', 'synthetic_task', 'unacked_recovery', 'worker_readiness']}))
    proof.chmod(0o600)
    dropins = tmp_path / 'dropins'
    dropins.mkdir()
    backup = tmp_path / 'backup'
    state = {'version': 6, 'running': True, 'keys': set(), 'faulted': False}
    counts = {}
    def event(name):
        counts[name] = counts.get(name, 0) + 1
        if fault == (name, counts[name]) and not state['faulted']:
            state['faulted'] = True
            raise RuntimeError('injected_after_' + name)
    monkeypatch.setattr(cutover, 'DATA', data)
    monkeypatch.setattr(cutover, 'CONFIG', config)
    monkeypatch.setattr(cutover, 'DROPIN', dropins / 'override.conf')
    monkeypatch.setattr(cutover, 'DRILL_ROOT', tmp_path / 'drills')
    monkeypatch.setattr(cutover, 'root_owned', lambda path: True)
    monkeypatch.setattr(cutover.os, 'geteuid', lambda: 0)
    monkeypatch.setattr(cutover.pwd, 'getpwnam', lambda _: SimpleNamespace(pw_uid=os.getuid(), pw_gid=os.getgid()))
    monkeypatch.setattr(cutover.time, 'sleep', lambda _: None)
    original_copytree = cutover.shutil.copytree
    def copytree(*args, **kwargs):
        result = original_copytree(*args, **kwargs)
        event('copytree')
        return result
    monkeypatch.setattr(cutover.shutil, 'copytree', copytree)
    original_rename = cutover.os.rename
    def rename(*args):
        original_rename(*args)
        event('rename')
    monkeypatch.setattr(cutover.os, 'rename', rename)
    def install(version, original):
        state['version'] = version
        config.write_bytes(original if version == 6 else b'aof-use-rdb-preamble no\n')
        event('install')
    monkeypatch.setattr(cutover, 'install_version', install)
    def service(action):
        state['running'] = action == 'start'
        if action == 'start' and (data / 'appendonly.aof').read_bytes() == b'original-queue-state':
            state['keys'].clear()
        event(action)
    monkeypatch.setattr(cutover, 'service', service)
    class Client:
        def client_id(self): return 1
        def client_list(self): return [{'id': '1'}]
        def dbsize(self): return len(state['keys'])
        def close(self): pass
        def save(self): pass
        def config_set(self, *args): pass
        def bgrewriteaof(self): pass
        def info(self, *args): return {'aof_last_write_status': 'ok', 'aof_enabled': 1}
        def rpush(self, key, *args): state['keys'].add(key)
        def hset(self, key, **kwargs): state['keys'].add(key)
        def zadd(self, key, *args): state['keys'].add(key)
        def set(self, key, *args, **kwargs): state['keys'].add(key)
        def delete(self, *keys): state['keys'].difference_update(keys)
    def connect(version):
        assert state['running']
        assert str(state['version']) == version.split('.')[0]
        return Client()
    monkeypatch.setattr(cutover, 'connect', connect)
    monkeypatch.setattr(cutover.redis, 'Redis', lambda **kwargs: Client())
    monkeypatch.setattr(cutover, 'fingerprint', lambda *args: {})
    monkeypatch.setattr(cutover, 'compare', lambda *args: 1)
    monkeypatch.setattr(cutover, 'wait_rewrite', lambda *_: None)
    monkeypatch.setattr(cutover, 'drill', lambda snapshot, destination: {
        'snapshot_sha256': hashlib.sha256(snapshot.read_bytes()).hexdigest()})
    monkeypatch.setattr(cutover, 'start_clone', lambda *args, **kwargs: (None, None, Client()))
    monkeypatch.setattr(cutover, 'stop_clone', lambda *_: None)
    monkeypatch.setattr(cutover, 'flatten_aof', lambda src, dst: dst.write_bytes(b'post7-queue-state'))
    # Remap the fixed host drop-in backup source; no real /etc path is read.
    def copytree_mapped(src, dst, **kwargs):
        if str(src) == '/etc/systemd/system/redis-server.service.d': src = dropins
        return copytree(src, dst, **kwargs)
    monkeypatch.setattr(cutover.shutil, 'copytree', copytree_mapped)
    monkeypatch.setattr(cutover.subprocess, 'run', lambda *args, **kwargs: SimpleNamespace(returncode=0))
    if fault:
        with pytest.raises(RuntimeError, match='injected_after_'):
            cutover.cutover(backup, proof)
        assert state['faulted'] and state['running'] and state['version'] == 6
        assert (data / 'appendonly.aof').read_bytes() == b'original-queue-state'
        assert config.read_bytes() == b'aof-use-rdb-preamble yes\n'
    else:
        report = cutover.cutover(backup, proof)
        assert report['production_redis6_rollback'] == 'passed'
        assert report['application_writers'] == 'still_stopped'
        assert state['running'] and state['version'] == 7 and not state['keys']
        assert (backup / 'immutable-redis6-data' / 'appendonly.aof').read_bytes() == b'original-queue-state'
