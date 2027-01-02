"""Synthetic postbox. Lists contain only header summaries, detail needs a pinned UID."""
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

        def response(self, key):
            return key, [b'88']

        def fetch(self, ids, fields):
            steps.append(ids)
            assert fields == '(UID INTERNALDATE BODY.PEEK[HEADER.FIELDS (FROM CONTENT-TYPE SUBJECT)]<0.4096>)'
            return 'OK', [p for i in range(int(ids.split(':')[0]), self.size+1)
                          for p in [(f'{i} (UID {i} INTERNALDATE " 1-Jan-2027 10:00:{i%60:02} +0100"'.encode(),
                                     b'From: private@example.test\r\nSubject: token-private\r\n\r\n'), b')']]
    monkeypatch.setattr(nr.imaplib, 'IMAP4_SSL', Fake)
    return Fake, steps


def test_separate_read_only_bounded(provider):
    fake, steps = provider
    fake.size = 37
    view = nr.overview()
    assert steps == ['TLS', '8:37', 'exit']
    assert view['total'] == 37 and len(view['items']) == 30
    assert view['items'][0] == dict(uid=37, kind='other', received_at=datetime(2027,1,1,9,0,37,tzinfo=timezone.utc))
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


def test_only_the_requested_uid_peek(provider, monkeypatch):
    cls, events = provider
    data = b'From: notifier@example.invalid\r\nSubject: Example\r\n\r\nSafe body.'
    def fetch(self, action, selector, spec):
        assert (action,selector)==('FETCH','37')
        events.append(spec)
        if 'RFC822.SIZE' in spec:
            return 'OK', [f'1 (UID 37 INTERNALDATE " 1-Jan-2027 10:00:00 +0100" RFC822.SIZE {len(data)})'.encode()]
        assert 'BODY.PEEK[]' in spec
        return 'OK', [(b'1 (BODY[]<0>',data),b' UID 37)']
    monkeypatch.setattr(cls, 'uid', fetch, raising=False)
    assert nr.detail(89,37) is None
    assert events==['TLS','exit']
    doc=nr.detail(88,37)
    assert doc['body']=='Safe body.' and doc['subject']=='Example'
    assert set(doc)=={'sender','subject','body','kind','received_at'}
    assert len(events)==6
    for new_id in (b' UID 38)',b' UID 37 UID 37)'):
        monkeypatch.setattr(cls,'uid',lambda *args: fetch(*args) if 'RFC822.SIZE' in args[-1]
                            else ('OK',[(b'1 (',data),new_id]))
        with pytest.raises(nr.MailUnavailable):
            nr.detail(88,37)
    for count in (0, nr.MAX_BYTES+1):
        monkeypatch.setattr(cls,'uid',lambda *a: ('OK',[f'1 (UID 37 RFC822.SIZE {count} INTERNALDATE " 1-Jan-2027 10:00:00 +0100")'.encode()]))
        with pytest.raises(nr.MailUnavailable):
            nr.detail(88,37)


@pytest.mark.parametrize('line,value', [
    ('Gebruik 1234 om in te loggen.', '1234'), ('Verificatiecode 12345', '12345'),
    ('"password": "abc123"', 'abc123'), ('Token = Qwert1234', 'Qwert1234'),
    ('Your code is: A234YZ', 'A234YZ'), ('Code:\n456789', '456789'),
    ('Open https://example.invalid/#token=PRIVATE', 'PRIVATE'),
])
def test_redaction_before_owner_response(line, value):
    from backend.services.support_read_text import readable
    raw = ('Subject: Veilig bericht\r\n\r\n' + line + '\nTot ziens').encode()
    cleaned = readable(raw)
    assert value not in str(cleaned) and 'Tot ziens' in cleaned['body']


def test_passive_body_strips_active_content_and_never_opens_file_parts():
    from backend.services.support_read_text import readable
    from email.message import EmailMessage
    msg=EmailMessage()
    msg['Subject']='Code: 882211'
    msg['From']='customer@example.invalid'
    msg.set_content('<head><style>SECRET</style></head><img src="https://track.invalid/p"><script>run()</script>'
                    '<p>Hallo &amp; welkom</p><a href="https://example.test/verify?token=SECRET">Bevestigen</a>'
                    '<p>https://reset.test/#token=PRIVATE</p><p>OTP: 232344</p>', subtype='html')
    msg.add_attachment(b'FILE-CONTENT',maintype='text',subtype='plain',filename='file.txt')
    result=readable(msg.as_bytes())
    assert 'Hallo & welkom' in result['body'] and result['sender']=='customer@example.invalid'
    for forbidden in ('run()', 'SECRET', 'https:', 'PRIVATE','<img','232344','882211','FILE-CONTENT'):
        assert forbidden not in json.dumps(result)
    forwarded=EmailMessage()
    forwarded.set_content('Original delivery notice')
    forwarded.add_attachment(msg)
    assert readable(forwarded.as_bytes())['body']=='Original delivery notice'
    with pytest.raises(nr.MailUnavailable):
        readable(b'X'*(nr.MAX_BYTES+1))
