"""Dedicated IMAP/SMTP adapters. No shared account mailer, model, tools or attachments."""
from __future__ import annotations

import imaplib
import re
import smtplib
import ssl
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser
from email.utils import format_datetime

from backend.services.support_settings import setting

MAX_BYTES = 256 * 1024
MAX_BODY = 16000
PAGE = 50
MAIL_ID = re.compile(r'<[a-zA-Z0-9._+-]{1,120}@[a-zA-Z0-9.-]{1,100}>')
ADDRESS = re.compile(r"[A-Za-z0-9_+-]+(?:\.[A-Za-z0-9_+-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}")
UNSAFE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]')


class MailUnavailable(Exception):
    """Fixed exception only. Never include a provider response or mailbox address."""


def safe_address(value: str) -> bool:
    return bool(isinstance(value, str) and len(value) <= 254 and ADDRESS.fullmatch(value)
                and len(value.partition('@')[0]) <= 64)


@dataclass(frozen=True, repr=False)
class Mailbox:
    address: str
    inbound: str
    outbound: str
    username: str
    password: str
    send_password: str
    send_enabled: bool

    @classmethod
    def configured(cls):
        read = setting
        provider = read('PROVIDER')
        if provider == 'mijndomein':
            # A dedicated postbus, not an alias in a personal/shared inbox.
            # Do not let a generic hostname override receive this credential.
            if any(read(k) for k in ('ADDRESS', 'USERNAME', 'IMAP_HOST', 'SMTP_HOST',
                                     'IMAP_PASSWORD', 'SMTP_PASSWORD')):
                return None
            address = 'support@fomoofficer.com'
            host = 'mail.mijndomein.nl'
            password = read('MAILBOX_APP_PASSWORD')
            release = read('SEND_ENABLED') == 'true'
            return cls(address, host, host, address, password, password if release else '', release)
        if provider or read('MAILBOX_APP_PASSWORD'):
            return None
        address = read('ADDRESS').lower()
        username = read('USERNAME') or address
        if not safe_address(address) or not safe_address(username):
            return None
        return cls(address, read('IMAP_HOST'), read('SMTP_HOST'), username, read('IMAP_PASSWORD'),
                   read('SMTP_PASSWORD'), read('SEND_ENABLED') == 'true')

    @property
    def can_read(self):
        return bool(self.password and safe_address('a@' + self.inbound))

    @property
    def can_send(self):
        return bool(self.send_enabled and self.send_password and safe_address('a@' + self.outbound))

    @property
    def identity(self):
        return (self.address, self.inbound, self.username)


@dataclass(frozen=True, repr=False)
class Letter:
    uid: int
    received: datetime
    sender: str
    subject: str
    body: str
    message_id: str | None
    blocked: bool


def _address(msg, key):
    headers = msg.get_all(key, [])
    if len(headers) != 1 or headers[0].defects or len(headers[0].addresses) != 1:
        return None
    address = headers[0].addresses[0].addr_spec
    if not safe_address(address) or any(group.display_name is not None for group in headers[0].groups):
        return None
    return address


def parse_letter(raw: bytes, uid: int, received: datetime, account: str) -> Letter | None:
    """Return bounded text only. Never render HTML or unwrap attached messages."""
    if not 0 < len(raw) <= MAX_BYTES or b'\x00' in raw:
        return None
    try:
        if raw.count(b'\n--') > 96:
            return None
        msg = BytesParser(policy=policy.default).parsebytes(raw)
        sender = _address(msg, 'From')
        if not sender or sender.lower() == account.lower():
            return None
        blocked = bool(msg.defects or len(msg.get_all('subject', [])) > 1)
        if 'reply-to' in msg and _address(msg, 'Reply-To') != sender:
            blocked = True
        if ('sender' in msg and _address(msg, 'Sender') != sender) or any(
                h in msg for h in ('list-id', 'list-unsubscribe', 'precedence', 'resent-from', 'x-auto-response-suppress')):
            blocked = True
        if (len(msg.get_all('auto-submitted', [])) > 1 or str(msg.get('auto-submitted', 'no')).lower() != 'no'
                or any(str(h).strip() == '<>' for h in msg.get_all('return-path', []))
                or sender.partition('@')[0].lower() in {'postmaster', 'mailer-daemon', 'noreply', 'no-reply'}):
            blocked = True
        title = str(msg.get('subject', '')).strip()
        if len(title) > 200 or UNSAFE.search(title) or '\r' in title or '\n' in title:
            return None
        mid = str(msg.get('message-id', ''))
        if len(msg.get_all('message-id', [])) != 1 or not MAIL_ID.fullmatch(mid):
            mid = None
        # A plain-text attachment or an embedded forwarded message cannot
        # become the customer's question, even inside another multipart.
        part = msg
        for depth in range(5):
            if part.get_filename() is not None or part.get_content_disposition() == 'attachment' or part.defects:
                return None
            if part.get_content_type() == 'text/plain':
                break
            if part.get_content_type() not in ('multipart/mixed', 'multipart/alternative', 'multipart/related'):
                return None
            children = list(part.iter_parts())
            if part.get_content_type() == 'multipart/alternative':
                choices = [p for p in children if p.get_content_type() == 'text/plain']
                if len(choices) != 1:
                    return None
                part = choices[0]
            elif children:
                part = children[0]
                blocked = blocked or len(children) > 1
            else:
                return None
        if part.get_content_type() != 'text/plain' or part.is_multipart() or part.defects:
            return None
        body = part.get_content(errors='strict').replace('\r\n', '\n').strip()
        if not body or len(body) > MAX_BODY or '\r' in body or UNSAFE.search(body) or part.defects:
            return None
        return Letter(uid, received, sender, title, body, mid, blocked)
    except (ValueError, TypeError, UnicodeError, LookupError, AttributeError, RecursionError, IndexError):
        return None


@dataclass(frozen=True)
class Batch:
    validity: int
    through: int
    letters: list[Letter] = field(repr=False)
    skipped: int = 0


def _positive(value):
    if not isinstance(value, bytes) or not re.fullmatch(rb'[1-9]\d{0,9}', value) or int(value) > 4294967295:
        raise MailUnavailable()
    return int(value)


def _fetch(client, uid, since):
    ok, rows = client.uid('FETCH', str(uid), '(UID RFC822.SIZE INTERNALDATE)')
    if ok != 'OK' or not rows or len(rows) != 1 or not isinstance(rows[0], bytes):
        raise MailUnavailable()
    meta = rows[0]
    if not re.search(rb'\bUID ' + str(uid).encode() + rb'\b', meta):
        raise MailUnavailable()
    size = re.search(rb'\bRFC822\.SIZE (\d+)\b', meta)
    internal = imaplib.Internaldate2tuple(meta)
    if not size or not internal:
        raise MailUnavailable()
    received = datetime.fromtimestamp(time.mktime(internal), timezone.utc)
    if received < since or received > datetime.now(timezone.utc) + timedelta(minutes=5) or not 0 < int(size[1]) <= MAX_BYTES:
        return None
    ok, data = client.uid('FETCH', str(uid), f'(UID BODY.PEEK[]<0.{MAX_BYTES}>)')
    if ok != 'OK' or not data or not isinstance(data[0], tuple) or len(data[0]) != 2:
        raise MailUnavailable()
    head, raw = data[0]
    # IMAP servers can return UID after the literal. Only metadata counts,
    # never message bytes. Reject other literal records in the same response.
    if not isinstance(head, bytes) or not isinstance(raw, bytes) or any(type(r) is not bytes for r in data[1:]):
        raise MailUnavailable()
    uids = re.findall(rb'\bUID (\d+)\b', b' '.join([head, *data[1:]]))
    if uids != [str(uid).encode()] or len(raw) != int(size[1]):
        raise MailUnavailable()
    return received, raw


def check_login(box: Mailbox, *, outgoing: bool = False):
    """Operator preflight only. No FETCH, flags, SMTP envelope or delivery."""
    if not box.can_read or (outgoing and not box.can_send):
        raise MailUnavailable()
    try:
        with imaplib.IMAP4_SSL(box.inbound, 993, ssl_context=ssl.create_default_context(), timeout=10) as client:
            client.login(box.username, box.password)
            if client.select('INBOX', readonly=True)[0] != 'OK':
                raise MailUnavailable()
            _positive(client.response('UIDVALIDITY')[1][0])
            _positive(client.response('UIDNEXT')[1][0])
        if outgoing:
            with smtplib.SMTP_SSL(box.outbound, 465, context=ssl.create_default_context(), timeout=12) as client:
                client.login(box.username, box.send_password)
    except Exception:
        raise MailUnavailable() from None


def pull(box: Mailbox, validity: int | None, last_uid: int) -> Batch:
    if not box.can_read:
        raise MailUnavailable()
    try:
        with imaplib.IMAP4_SSL(box.inbound, 993, ssl_context=ssl.create_default_context(), timeout=10) as client:
            client.login(box.username, box.password)
            if client.select('INBOX', readonly=True)[0] != 'OK':
                raise MailUnavailable()
            current = _positive(client.response('UIDVALIDITY')[1][0])
            next_uid = _positive(client.response('UIDNEXT')[1][0])
            # A reset requires a separate operator reconciliation, never a replay.
            if validity is not None and (current != validity or next_uid <= last_uid):
                raise MailUnavailable()
            end = next_uid - 1
            low = max(1, next_uid - PAGE) if validity is None else last_uid + 1
            if end < low:
                return Batch(current, end, [])
            ok, rows = client.uid('SEARCH', None, 'UID', f'{low}:{end}')
            if ok != 'OK' or not rows or len(rows) != 1 or type(rows[0]) is not bytes:
                raise MailUnavailable()
            numbers = sorted({_positive(token) for token in rows[0].split()})
            if any(uid < low or uid > end for uid in numbers):
                raise MailUnavailable()
            since = datetime.now(timezone.utc) - timedelta(days=30)
            letters = []
            for uid in numbers[:PAGE]:
                item = _fetch(client, uid, since)
                if item:
                    letter = parse_letter(item[1], uid, item[0], box.address)
                    if letter:
                        letters.append(letter)
            through = numbers[PAGE-1] if len(numbers) > PAGE else end
            return Batch(current, through, letters, min(PAGE, len(numbers)) - len(letters))
    except Exception:
        raise MailUnavailable() from None


def deliver(box: Mailbox, recipient: str, original_id: str | None, subject: str, answer: str, outbound_id: str):
    """One exact text part, one envelope recipient, TLS, no provider retry."""
    if not box.can_send or not safe_address(recipient) or box.address.lower() == recipient.lower():
        raise MailUnavailable()
    mail = EmailMessage(policy=policy.SMTP)
    mail['From'] = box.address
    mail['To'] = recipient
    mail['Date'] = format_datetime(datetime.now(timezone.utc))
    mail['Subject'] = subject if subject.lower().startswith('re:') else 'Re: ' + subject
    mail['Message-ID'] = outbound_id
    mail['Auto-Submitted'] = 'no'
    if original_id:
        mail['In-Reply-To'] = original_id
        mail['References'] = original_id
    mail.set_content(answer, charset='utf-8', cte='quoted-printable')
    with smtplib.SMTP_SSL(box.outbound, 465, context=ssl.create_default_context(), timeout=12) as client:
        client.login(box.username, box.send_password)
        if client.send_message(mail, from_addr=box.address, to_addrs=[recipient]):
            raise MailUnavailable()
