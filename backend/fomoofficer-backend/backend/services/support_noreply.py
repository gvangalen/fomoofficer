"""Read-only, owner-only summary of the account mailbox. Never expose a raw header."""
import imaplib
import os
import re
import ssl
from datetime import datetime, timezone
from email import policy
from email.parser import BytesHeaderParser

from backend.services.support_mail import MailUnavailable

HOST = 'mail.mijndomein.nl'
ADDRESS = 'noreply@fomoofficer.com'
LIMIT = 30
_HEADERS = '(INTERNALDATE BODY.PEEK[HEADER.FIELDS (FROM CONTENT-TYPE SUBJECT)]<0.4096>)'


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


def overview():
    # Use the existing transactional account only at the fixed Mijndomein TLS endpoint.
    # No host, postbox, search expression or message selector comes from the client.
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
                return dict(total=0, items=[])
            first = max(1, total - LIMIT + 1)
            status, rows = client.fetch(f'{first}:{total}', _HEADERS)
            if status != 'OK':
                raise MailUnavailable()
            items = {}
            for row in rows:
                if isinstance(row, bytes):
                    continue
                meta, raw = row
                seq = int(meta.split(b' ', 1)[0])
                if seq in items or not first <= seq <= total or len(raw) > 4096:
                    raise MailUnavailable()
                items[seq] = dict(kind=_kind(raw), received_at=_timestamp(meta))
            if len(items) != total - first + 1:
                raise MailUnavailable()
            return dict(total=total, items=[items[index] for index in sorted(items, reverse=True)])
    except Exception:
        raise MailUnavailable() from None
