import importlib.util
from pathlib import Path
import time

import pytest

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('redis_upgrade_probe', ROOT / 'ops/deploy/redis_upgrade_probe.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def test_comparison_detects_changed_queue_order_even_with_same_keys_and_count():
    with pytest.raises(RuntimeError, match='key_type_or_value_mismatch'):
        probe.compare({(0, b'q'): ('list', 'first-second', None)},
                      {(0, b'q'): ('list', 'second-first', None)})


def test_comparison_allows_natural_expiration_but_not_missing_persistent_data():
    expired = time.time() * 1000 - 1000
    assert probe.compare({(1, b'old'): ('string', 'digest', expired)}, {}) == 0
    with pytest.raises(RuntimeError, match='key_identity_mismatch'):
        probe.compare({(15, b'queue'): ('list', 'digest', None)}, {})


def test_absolute_expiration_must_be_preserved():
    expiry = time.time() * 1000 + 600000
    expected = {(1, b'key'): ('string', 'digest', expiry)}
    assert probe.compare(expected, {(1, b'key'): ('string', 'digest', expiry + 100)}) == 1
    with pytest.raises(RuntimeError, match='absolute_expiry_mismatch'):
        probe.compare(expected, {(1, b'key'): ('string', 'digest', expiry + 30000)})


def test_manifest_replay_uses_base_then_sequence_order_and_ignores_history(tmp_path):
    folder = tmp_path / 'appendonlydir'
    folder.mkdir()
    (folder / 'appendonly.aof.manifest').write_text(
        'file old.aof seq 1 type h\nfile next.aof seq 3 type i\n'
        'file base.aof seq 2 type b\nfile first.aof seq 2 type i\n')
    for name, value in [('old.aof', b'ignored'), ('next.aof', b'3'),
                        ('base.aof', b'*1\r\n'), ('first.aof', b'2')]:
        (folder / name).write_bytes(value)
    target = tmp_path / 'flat.aof'
    probe.flatten_aof(tmp_path, target)
    assert target.read_bytes() == b'*1\r\n23'


@pytest.mark.parametrize('name', ['../outside.aof', '/outside.aof'])
def test_manifest_cannot_read_outside_its_directory(tmp_path, name):
    folder = tmp_path / 'appendonlydir'
    folder.mkdir()
    (folder / 'appendonly.aof.manifest').write_text(f'file {name} seq 1 type b\n')
    with pytest.raises(RuntimeError, match='unsafe_aof_manifest_entry'):
        probe.flatten_aof(tmp_path, tmp_path / 'out.aof')


def test_redis7_rdb_aof_base_is_never_passed_to_redis6(tmp_path):
    folder = tmp_path / 'appendonlydir'
    folder.mkdir()
    (folder / 'appendonly.aof.manifest').write_text('file base.rdb seq 1 type b\n')
    (folder / 'base.rdb').write_bytes(b'REDIS0011')
    with pytest.raises(RuntimeError, match='rdb_aof_base_cannot_load_in_redis6'):
        probe.flatten_aof(tmp_path, tmp_path / 'out.aof')
