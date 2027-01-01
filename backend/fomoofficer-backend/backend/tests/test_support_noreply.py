"""Only synthetic mailbox headers. The adapter may not retrieve private content."""
import json
from datetime import datetime, timezone

import pytest

from backend.services import support_noreply as nr
from backend.services.auth_service import EMAIL_VERIFICATION_COPY, PASSWORD_RESET_COPY


@pytest.fixture
def provider(monkeypatch):
    monkeypatch.setenv('EMAIL_HOST', nr.HOST)
    monkeypatch.setenv('EMAIL_USERNAME', nr.ADDRESS)
    monkeypatch.setenv('EMAIL_PASSWORD', 'fixture-only')
    steps = []
    class Fake:
        size = 1

        def __init__(self, host, port, ssl_context, timeout):
            assert host == nr.HOST and port == 993 and ssl_context.check_hostname and timeout == 10
            steps.append('TLS')

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            steps.append('exit')

        def login(self, name, key):
            assert name == nr.ADDRESS and key == 'fixture-only'

        def select(self, folder, readonly=False):
            assert folder == 'INBOX' and readonly
            return 'OK', [str(self.size).encode()]

        def fetch(self, ids, fields):
            steps.append(ids)
            assert fields == '(INTERNALDATE BODY.PEEK[HEADER.FIELDS (FROM CONTENT-TYPE SUBJECT)]<0.4096>)'
            return 'OK', [p for i in range(int(ids.split(':')[0]), self.size+1)
                          for p in [(f'{i} (INTERNALDATE " 1-Jan-2027 10:00:{i%60:02} +0100"'.encode(),
                                     b'From: private@example.test\r\nSubject: token-private\r\n\r\n'), b')']]
    monkeypatch.setattr(nr.imaplib, 'IMAP4_SSL', Fake)
    return Fake, steps


def test_separate_read_only_bounded(provider):
    fake, steps = provider
    fake.size = 37
    view = nr.overview()
    assert steps == ['TLS', '8:37', 'exit']
    assert view['total'] == 37 and len(view['items']) == 30
    assert view['items'][0] == dict(kind='other', received_at=datetime(2027,1,1,9,0,37,tzinfo=timezone.utc))
    assert view['items'][-1]['received_at'].second == 8
    assert 'private' not in json.dumps(view, default=str)
    fake.size = 0
    assert nr.overview() == {'total':0, 'items':[]}
    assert steps[-2:] == ['TLS', 'exit']


@pytest.mark.parametrize('key,value', [('EMAIL_HOST','fake.invalid'),('EMAIL_USERNAME','support@example.test'),('EMAIL_PASSWORD','')])
def test_fail_closed(provider, monkeypatch, key, value):
    monkeypatch.setenv(key, value)
    with pytest.raises(nr.MailUnavailable):
        nr.overview()
    assert not provider[1]


def test_no_provider_echo_or_partial_snapshot(provider, monkeypatch):
    fake, _ = provider
    for data in [[], [(b'1 x',b'x')], [(b'1 x',b'x'*4097)], [None]]:
        monkeypatch.setattr(fake,'fetch',lambda *args: ('OK',data))
        with pytest.raises(nr.MailUnavailable):
            nr.overview()
    def reject(*args):
        raise ValueError('PRIVATE')
    monkeypatch.setattr(fake,'login',reject)
    with pytest.raises(nr.MailUnavailable) as err:
        nr.overview()
    assert not str(err.value)


def test_categories_do_not_export_login_mail():
    def kind(sender, subject):
        return nr._kind(f'From: {sender}\r\nSubject: {subject}\r\n\r\n'.encode())
    for subject, _ in EMAIL_VERIFICATION_COPY.values():
        assert kind(nr.ADDRESS,subject)=='verification'
        assert kind('other@example.test',subject)=='other'
    for entry in PASSWORD_RESET_COPY.values():
        assert kind(nr.ADDRESS,entry['subject'])=='reset'
    assert kind('mailer-daemon@example.test','anything')=='report'
    assert kind(nr.ADDRESS,'Private link')=='account'
