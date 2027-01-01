"""Temporary private files only. No external postbus or deployment credentials."""
import os

import pytest

from backend.scripts import setup_support_mailbox as setup
from backend.services import support_settings as settings, support_mail as mail
from backend.services.support_inbox import owner_id, Scope, SupportError


@pytest.fixture
def local_profile(monkeypatch, tmp_path):
    for k in tuple(os.environ):
        if k.startswith('SUPPORT_'):
            monkeypatch.delenv(k)
    monkeypatch.setattr(settings, 'DIRECTORY', tmp_path.resolve() / 'profile')
    monkeypatch.setenv('APP_ENV', 'production')
    checks = []

    def fixture_login(box, *, outgoing):
        assert outgoing and box.can_send and box.can_read
        assert box.address == box.username == 'support@fomoofficer.com'
        assert box.inbound == box.outbound == 'mail.mijndomein.nl'
        checks.append(True)

    monkeypatch.setattr(mail, 'check_login', fixture_login)
    monkeypatch.setattr(mail, 'deliver', lambda *args: pytest.fail('must never release mail'))
    monkeypatch.setattr(mail, 'pull', lambda *args: pytest.fail('must never import'))
    return settings.DIRECTORY / settings.PROFILE, checks


def test_setup_activates_only_one_owner_after_read_only_checks(local_profile, monkeypatch):
    file, checks = local_profile
    assert owner_id() is None
    setup.install(51, 'synthetic-only')
    assert checks == [True] and owner_id() == 51 and file.stat().st_mode & 0o777 == 0o600
    scope = Scope.load(dict(id=51, role='admin'), 'synthetic-session')
    assert scope.box.can_send and 'synthetic-only' not in repr(scope)
    assert settings.setting('POLL_ENABLED') == 'false'
    with pytest.raises(SupportError) as rejected:
        Scope.load(dict(id=61, role='admin'), 'other-session')
    assert rejected.value.status == 404
    first = file.read_bytes()
    with pytest.raises(ValueError):
        setup.install(61, 'another')
    assert checks == [True] and file.read_bytes() == first
    monkeypatch.setenv('APP_ENV', 'staging')
    assert owner_id() is None
    monkeypatch.setenv('APP_ENV', 'production')
    monkeypatch.setenv('SUPPORT_ENABLED', 'false')
    assert owner_id() is None
    monkeypatch.delenv('SUPPORT_ENABLED')
    file.chmod(0o644)
    assert owner_id() is None
    file.chmod(0o600)
    file.parent.chmod(0o755)
    assert owner_id() is None
    file.parent.chmod(0o700)
    file.write_bytes(b'{}')
    assert owner_id() is None


def test_rejected_login_keeps_inbox_disabled_and_never_switches_password(local_profile, monkeypatch):
    file, checks = local_profile
    def reject(*args, **kwargs):
        raise mail.MailUnavailable()
    monkeypatch.setattr(mail, 'check_login', reject)
    with pytest.raises(mail.MailUnavailable):
        setup.install(51, 'invalid-test-only')
    assert not file.exists() and owner_id() is None
    for password in ('', 'bad\n', 'a'*400):
        with pytest.raises(ValueError):
            setup.install(51, password)
    assert not checks
