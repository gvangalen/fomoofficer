"""Read-only, owner-only overview and on-demand reading of the account mailbox. Never expose a raw header."""
import imaplib
import os
import re
import ssl
from datetime import datetime, timezone
from email import policy
from email.parser import BytesHeaderParser

from backend.services.support_mail import MAX_BYTES, MailUnavailable
from backend.services.support_read_text import readable

HOST = 'mail.mijndomein.nl'
ADDRESS = 'noreply@fomoofficer.com'
LIMIT = 30
_HEADERS = '(UID INTERNALDATE BODY.PEEK[HEADER.FIELDS (FROM CONTENT-TYPE SUBJECT)]<0.4096>)'


def _kind(raw):
    try:
        msg = BytesHeaderParser(policy=policy.default).parsebytes(raw)
        sender = msg['From']
        if msg.get_content_type() == 'multipart/report':
            return 'report'
        if not sender or len(sender.addresses) != 1:
            return 'other'
        source = sender.addresses[0]
        if source.username.lower() in ('mailer-daemon', 'postmaster'):
            return 'report'
        if source.addr_spec.lower() != ADDRESS:
            return 'other'
        # An inbound copy can be spoofed. This label is never evidence of a signup.
        from backend.services.auth_service import EMAIL_VERIFICATION_COPY, PASSWORD_RESET_COPY
        subject = str(msg['Subject'] or '').strip()
        if any(subject == pair[0] for pair in EMAIL_VERIFICATION_COPY.values()):
            return 'verification'
        if any(subject == entry['subject'] for entry in PASSWORD_RESET_COPY.values()):
            return 'reset'
        return 'account'
    except (ValueError, TypeError, UnicodeError, LookupError, AttributeError, IndexError, RecursionError):
        return 'other'


def _timestamp(meta):
    match = re.search(rb'INTERNALDATE "([^"]+)"', meta)
    if not match:
        raise MailUnavailable()
    return datetime.strptime(match[1].decode('ascii').strip(), '%d-%b-%Y %H:%M:%S %z').astimezone(timezone.utc)


def _number(value):
    if type(value) is not bytes or not re.fullmatch(rb'[1-9]\d{0,9}', value) or int(value) > 4294967295:
        raise MailUnavailable()
    return int(value)


def _mailbox(operation):
    # All requests are constrained to the same TLS host, account and read-only INBOX.
    if (os.getenv('EMAIL_HOST') != HOST or os.getenv('EMAIL_USERNAME', '').lower() != ADDRESS
            or not os.getenv('EMAIL_PASSWORD')):
        raise MailUnavailable()
    try:
        with imaplib.IMAP4_SSL(HOST, 993, ssl_context=ssl.create_default_context(), timeout=10) as client:
            client.login(ADDRESS, os.environ['EMAIL_PASSWORD'])
            status, counts = client.select('INBOX', readonly=True)
            if status != 'OK' or not counts or not counts[0].isdigit():
                raise MailUnavailable()
            total = int(counts[0])
            if not total:
                return operation(client, 0, None)
            label, values = client.response('UIDVALIDITY')
            if label != 'UIDVALIDITY' or not values or len(values) != 1:
                raise MailUnavailable()
            return operation(client, total, _number(values[0]))
    except Exception:
        raise MailUnavailable() from None


def overview():
    return _mailbox(_list)


def _list(client, total, validity):
    if not total:
        return dict(total=0, items=[])
    first = max(1, total - LIMIT + 1)
    status, rows = client.fetch(f'{first}:{total}', _HEADERS)
    if status != 'OK':
        raise MailUnavailable()
    items = {}
    pending = None
    for row in rows:
        if isinstance(row, bytes):
            if pending is not None:
                head, raw = pending
                pending = None
                meta = head + b' ' + row
                seq = int(head.split(b' ', 1)[0])
                uids = re.findall(rb'\bUID (\d+)\b', meta)
                if (seq in items or not first <= seq <= total or len(raw) > 4096 or len(uids) != 1):
                    raise MailUnavailable()
                items[seq] = dict(uid=_number(uids[0]), kind=_kind(raw), received_at=_timestamp(meta))
            continue
        if pending or not isinstance(row, tuple) or len(row)!=2:
            raise MailUnavailable()
        pending = row
    if pending or len(items) != total - first + 1 or len({v['uid'] for v in items.values()}) != len(items):
        raise MailUnavailable()
    return dict(total=total, validity=validity, items=[items[index] for index in sorted(items, reverse=True)])


def detail(validity, uid):
    def read(client, total, current):
        if not total or validity != current:
            return None
        status, rows = client.uid('FETCH', str(uid), '(UID RFC822.SIZE INTERNALDATE)')
        if status != 'OK' or not rows or rows == [None]:
            return None
        expected = [str(uid).encode('ascii')]
        if len(rows) != 1 or type(rows[0]) is not bytes or re.findall(rb'\bUID (\d+)\b', rows[0]) != expected:
            raise MailUnavailable()
        sizes = re.findall(rb'\bRFC822.SIZE (\d+)\b', rows[0])
        if len(sizes) != 1 or not 1 <= int(sizes[0]) <= MAX_BYTES:
            raise MailUnavailable()
        received_at = _timestamp(rows[0])
        status, literals = client.uid('FETCH', str(uid), f'(UID BODY.PEEK[]<0.{MAX_BYTES}>)')
        if (status != 'OK' or not literals or type(literals[0]) is not tuple or len(literals[0]) != 2
                or any(type(tail) is not bytes for tail in literals[1:])):
            raise MailUnavailable()
        meta, raw = literals[0]
        if len(raw) != int(sizes[0]) or re.findall(rb'\bUID (\d+)\b', b' '.join([meta, *literals[1:]])) != expected:
            raise MailUnavailable()
        return dict(received_at=received_at, kind=_kind(raw), **readable(raw))
    return _mailbox(read)
