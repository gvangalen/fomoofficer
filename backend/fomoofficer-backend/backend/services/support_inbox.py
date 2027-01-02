"""Support inbox: read-only intake, local suggestions and human-only SMTP release."""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import text

from backend.services import support_mail as mail, support_noreply
from backend.services.support_settings import setting


class SupportError(Exception):
    def __init__(self, status, code):
        self.status = status
        self.code = code
        super().__init__(code)


def unavailable():
    raise SupportError(503, 'SUPPORT_UNAVAILABLE')


def owner_id():
    value = setting('OWNER_USER_ID')
    if not re.fullmatch('[1-9][0-9]{0,9}', value) or int(value) > 2147483647:
        return None
    return int(value)


def suggestion(subject: str, body: str) -> tuple[str, str | None]:
    """The mail only selects a fixed text. No tools, account lookup or external inference."""
    question = (subject + '\n' + body).casefold()
    if any(term in question for term in ('fraude', 'hacked', 'gehackt', 'terugbetaling', 'refund',
                                         'beveiligingslek', 'withdrawal', 'phishing', 'seed phrase',
                                         'account verwijderen', 'verwijder mijn', 'delete my account',
                                         'bankrekening', 'chargeback', 'gestolen', 'privésleutel', 'private key',
                                         'api_secret', 'herstelzin', 'unauthorized', 'niet door mij', 'niet van mij',
                                         'storting kwijt', 'advies over', 'beleggingsadvies', 'suspicious')):
        return 'manual', None
    if any(term in question for term in ('wachtwoord', 'password', 'passwort')):
        answer = ('Kies op het inlogscherm “Wachtwoord vergeten?” en vul het e-mailadres van je account in. '
                  'Controleer ook je spammap. Gebruik de meest recente herstelmail en deel de link met niemand.')
        topic = 'password'
    elif any(term in question for term in ('bevestigingsmail', 'verificatiemail', 'bevestigingslink', 'activatiemail')):
        answer = ('Controleer je spammap en de spelling van het e-mailadres waarmee je je hebt geregistreerd. '
                  'Op het inlogscherm kun je een nieuwe bevestigingslink aanvragen. '
                  'Gebruik alleen de laatste mail en stuur de link niet door.')
        topic = 'verification'
    elif any(term in question for term in ('api-sleutel', 'api key', 'api-key', 'koppelen', 'koppeling', 'exchange verbinden')):
        answer = ('Controleer of je de juiste beurs en rekening hebt gekozen en of de verbinding nog actief is. '
                  'Stuur ons alleen de naam van de beurs en de foutmelding zonder sleutels of accountgegevens. '
                  'Schakel geen opnamerechten in.')
        topic = 'connection'
    elif any(term in question for term in ('inloggen', 'inlogcode', 'login', 'log in', '2fa', 'aanmelden')):
        answer = ('Controleer of je inlogt met het e-mailadres waarmee je je hebt aangemeld en of het adres is bevestigd. '
                  'Laat weten bij welke stap je vastloopt en welke melding je ziet, zonder de code of link te delen.')
        topic = 'login'
    elif any(term in question for term in ('foutmelding', 'blijft laden', 'loopt vast', 'crasht', 'wit scherm', 'error 5')):
        answer = ('Ververs het scherm en controleer of het probleem terugkomt. '
                  'Op welk apparaat en in welke browser of app gebeurt dit? '
                  'Noteer het tijdstip en de foutmelding zonder persoonlijke gegevens.')
        topic = 'technical'
    else:
        answer = ('Kun je aangeven op welk scherm het probleem optreedt en wat er gebeurde vlak voordat je het merkte? '
                  'Met de exacte foutmelding zonder persoonsgegevens kunnen we gerichter meekijken.')
        topic = 'general'
    return topic, ('Hallo,\n\nBedankt voor je bericht. ' + answer +
                   '\n\nDeel geen wachtwoorden, inlogcodes of API-sleutels met ons.\n\nMet vriendelijke groet,\nFOMO Support')


@dataclass(frozen=True)
class Scope:
    owner: int
    sid: str = field(repr=False)
    box: mail.Mailbox | None = field(repr=False)
    cipher: Fernet | None = field(repr=False)

    @classmethod
    def load(cls, actor, sid):
        if actor.get('role') != 'admin' or not isinstance(sid, str) or not sid:
            raise SupportError(403, 'SUPPORT_OWNER_REQUIRED')
        # A genuine admin without mailbox access may still use the other admin pages.
        # The shared web client reserves 403 for revoking the entire admin shell.
        if type(actor.get('id')) is not int or actor['id'] != owner_id():
            raise SupportError(404, 'SUPPORT_OWNER_REQUIRED')
        return cls.configured(actor['id'], sid)

    @classmethod
    def configured(cls, owner, sid):
        box = mail.Mailbox.configured()
        key = setting('CONTENT_KEY')
        if not box or not key or setting('ENABLED') != 'true':
            return cls(owner, sid, None, None)
        try:
            return cls(owner, sid, box, Fernet(key.encode('ascii')))
        except (ValueError, UnicodeError):
            unavailable()

    @property
    def key(self):
        if not self.box or not self.cipher:
            unavailable()
        return hashlib.sha256(json.dumps(self.box.identity).encode()).hexdigest()

    def seal(self, id_, payload):
        # Bind ciphertext to this row and mailbox. SQL/logs never receive message text.
        return self.cipher.encrypt(json.dumps([self.owner, self.key, str(id_), payload]).encode())

    def read(self, row):
        try:
            owner, key, item, data = json.loads(self.cipher.decrypt(bytes(row['payload'])))
            if (owner, key, item) != (self.owner, self.key, str(row['id'])):
                unavailable()
            return data
        except (InvalidToken, ValueError, TypeError):
            unavailable()


async def _check_actor(db, scope: Scope, *, fresh=False):
    # Revalidate the actual session in the write transaction. Test tokens
    # without a durable admin SID never reach private mail. Lock user first.
    row = (await db.execute(text("""
        SELECT s.created_at = u.last_login_at
            AND u.last_login_at BETWEEN (now() AT TIME ZONE 'UTC') - interval '30 minutes'
                                     AND (now() AT TIME ZONE 'UTC')
            AND NOT EXISTS (SELECT 1 FROM auth_refresh_sessions previous
                            WHERE previous.user_id=u.id AND previous.replaced_by_jti=s.jti) AS is_fresh
        FROM users u JOIN auth_refresh_sessions s ON s.user_id=u.id
        WHERE u.id=:owner AND u.role='admin' AND u.is_active IS TRUE AND u.email_verified_at IS NOT NULL
          AND u.deletion_requested_at IS NULL AND u.email_verification_blocked_at IS NULL
          AND s.jti=:sid AND s.revoked_at IS NULL AND s.rotated_at IS NULL
          AND s.expires_at > (now() AT TIME ZONE 'UTC') FOR SHARE OF u,s
    """), {'owner': scope.owner, 'sid': scope.sid})).mappings().first()
    if not row or scope.owner != owner_id():
        raise SupportError(403, 'SUPPORT_OWNER_REQUIRED')
    if fresh and row['is_fresh'] is not True:
        raise SupportError(409, 'SUPPORT_SIGN_IN_AGAIN')


def _view(scope, row, detail=True):
    data = scope.read(row)
    result = dict(id=str(row['id']), sender=data['sender'], subject=data['subject'],
                  received_at=row['received_at'], phase=row['display_phase'], version=row['version'])
    if detail:
        result.update(body=data['body'], draft=data['draft'], draft_source=data['draft_source'],
                      topic=data['topic'], sent_at=row['sent_at'])
    return result


# A stale worker or a lost acknowledgement cannot release a second attempt.
# A late positive acknowledgement can still turn that same claim into "sent".
_SELECT = """
    SELECT *, CASE WHEN phase='sending' AND claimed_at < now() - interval '2 minutes'
              THEN 'uncertain' ELSE phase END AS display_phase
      FROM support_messages
     WHERE mailbox_key=:key AND owner_id=:owner AND imported_at > now() - interval '30 days'
"""


async def inbox(db, scope, offset, limit):
    async with db.begin():
        await _check_actor(db, scope)
        items = []
        if scope.box:
            rows = (await db.execute(text(_SELECT + """
                ORDER BY received_at DESC, id DESC LIMIT :take OFFSET :offset
            """), dict(key=scope.key, owner=scope.owner, take=limit+1, offset=offset))).mappings().all()
            items = [_view(scope, row, False) for row in rows]
        return dict(items=items[:limit], has_more=len(items) > limit,
                    mailbox_ready=bool(scope.box and scope.box.can_read),
                    send_ready=bool(scope.box and scope.box.can_send))


async def noreply(db, scope):
    # No database locks held across TLS. Also recheck the session on return.
    async with db.begin():
        await _check_actor(db, scope)
    snapshot = await asyncio.to_thread(support_noreply.overview)
    async with db.begin():
        await _check_actor(db, scope)
        counts = (await db.execute(text("""
            SELECT count(*) AS registrations, count(email_verified_at) AS verified
              FROM users
             WHERE created_at BETWEEN (now() AT TIME ZONE 'UTC') - interval '24 hours'
                                  AND now() AT TIME ZONE 'UTC'
               AND deletion_requested_at IS NULL
        """))).mappings().one()
    items = []
    for row in snapshot['items']:
        reference = scope.cipher.encrypt(json.dumps([
            'noreply-detail-v1', scope.owner, scope.key, support_noreply.ADDRESS,
            snapshot['validity'], row['uid']
        ]).encode('ascii')).decode('ascii')
        items.append(dict(ref=reference, kind=row['kind'], received_at=row['received_at']))
    return dict(total=snapshot['total'], items=items,
                registrations=counts['registrations'], verified=counts['verified'])


async def noreply_detail(db, scope, ref):
    async with db.begin():
        await _check_actor(db, scope)
    try:
        version, owner, key, box, validity, uid = json.loads(scope.cipher.decrypt(ref.encode('ascii'), ttl=1800))
        if (version != 'noreply-detail-v1' or owner != scope.owner or key != scope.key
                or box != support_noreply.ADDRESS or any(type(n) is not int or not 1 <= n <= 4294967295
                                                       for n in (validity, uid))):
            raise ValueError()
    except (InvalidToken, TypeError, UnicodeError, ValueError):
        raise SupportError(409, 'SUPPORT_CHANGED') from None
    data = await asyncio.to_thread(support_noreply.detail, validity, uid)
    async with db.begin():
        await _check_actor(db, scope)
        if data is None:
            raise SupportError(409, 'SUPPORT_CHANGED')
        return dict(ref=ref, **data)


async def _message(db, scope, id_, *, lock=False):
    row = (await db.execute(text(_SELECT + " AND id=:id" + (' FOR UPDATE' if lock else '')),
                            dict(owner=scope.owner, key=scope.key, id=id_))).mappings().first()
    if not row:
        raise SupportError(404, 'SUPPORT_NOT_FOUND')
    return row


async def detail(db, scope, id_):
    async with db.begin():
        await _check_actor(db, scope)
        return _view(scope, await _message(db, scope, id_))


async def _check_import_owner(db, scope):
    if scope.sid:
        return await _check_actor(db, scope)
    # Only the read-only local scheduler can import without a browser login.
    if (setting('POLL_ENABLED') != 'true' or not scope.owner or scope.owner != owner_id()
            or await db.scalar(text("""
                SELECT id FROM users WHERE id=:owner AND role='admin' AND is_active IS TRUE
                  AND email_verified_at IS NOT NULL AND deletion_requested_at IS NULL
                  AND email_verification_blocked_at IS NULL FOR SHARE
            """), {'owner': scope.owner}) != scope.owner):
        raise SupportError(403, 'SUPPORT_OWNER_REQUIRED')


async def sync(db, scope):
    # No row locks or checked-out DB connection during a slow mailbox read.
    async with db.begin():
        await _check_import_owner(db, scope)
        previous = (await db.execute(text(
            'SELECT validity,last_uid FROM support_inbox_cursor WHERE mailbox_key=:key'
        ), {'key': scope.key})).first()
    validity, last = tuple(previous) if previous else (None, 0)
    if not scope.box or not scope.box.can_read:
        unavailable()
    batch = await asyncio.to_thread(mail.pull, scope.box, validity, last)
    async with db.begin():
        await _check_import_owner(db, scope)
        # Compare-and-swap the cursor and import in the same transaction.
        params = dict(key=scope.key, validity=batch.validity, last=last, through=batch.through)
        if validity is None:
            sql = """INSERT INTO support_inbox_cursor(mailbox_key,validity,last_uid)
                     VALUES (:key,:validity,:through) ON CONFLICT DO NOTHING RETURNING last_uid"""
        else:
            sql = """UPDATE support_inbox_cursor SET last_uid=:through,checked_at=now()
                     WHERE mailbox_key=:key AND validity=:validity AND last_uid=:last
                     AND :through >= last_uid RETURNING last_uid"""
        if (await db.execute(text(sql), params)).scalar_one_or_none() is None:
            raise SupportError(409, 'SUPPORT_CHANGED')
        for letter in batch.letters:
            id_ = uuid4()
            if not last < letter.uid <= batch.through:
                unavailable()
            topic, draft = ('manual', None) if letter.blocked else suggestion(letter.subject, letter.body)
            content = dict(sender=letter.sender, subject=letter.subject, body=letter.body,
                           original_id=letter.message_id, topic=topic, draft=draft,
                           draft_source='local_guide' if draft else None)
            phase = 'blocked' if letter.blocked else ('draft' if draft else 'new')
            await db.execute(text("""
                INSERT INTO support_messages
                   (id,owner_id,mailbox_key,validity,uid,received_at,payload,phase)
                VALUES (:id,:owner,:key,:validity,:uid,:received,:payload,:phase)
            """), dict(id=id_, owner=scope.owner, key=scope.key, validity=batch.validity,
                       uid=letter.uid, received=letter.received, payload=scope.seal(id_, content), phase=phase))
    return dict(imported=len(batch.letters), skipped=batch.skipped)


async def _change(db, scope, row, phase, data):
    await db.execute(text("""
        UPDATE support_messages SET payload=:payload, version=version+1, phase=:phase,
            approved_at=CASE WHEN :phase='approved' THEN clock_timestamp()
                             WHEN :phase='sending' THEN approved_at ELSE NULL END,
            claimed_at=CASE WHEN :phase='sending' THEN clock_timestamp() ELSE NULL END
          WHERE id=:id AND owner_id=:owner AND mailbox_key=:key AND version=:version
    """), dict(payload=scope.seal(row['id'], data), phase=phase, id=row['id'], owner=scope.owner,
               key=scope.key, version=row['version']))
    return _view(scope, await _message(db, scope, row['id']))


def clean_reply(draft):
    if (type(draft) is not str or len(draft) > 8000 or not draft.strip()
            or any(ch != '\n' and unicodedata.category(ch) in ('Cf', 'Cc') for ch in draft)
            or len(draft.encode('utf-16-le', errors='surrogatepass')) > 16000):
        raise SupportError(422, 'SUPPORT_INVALID')
    try:
        draft.encode('utf-8')
    except UnicodeError:
        raise SupportError(422, 'SUPPORT_INVALID') from None
    return draft


async def act(db, scope: Scope, action: str, id_: UUID, version: int, draft=None):
    if action not in ('suggest', 'save', 'approve', 'send'):
        raise SupportError(422, 'SUPPORT_INVALID')
    if action != 'save' and draft is not None:
        raise SupportError(422, 'SUPPORT_INVALID')
    async with db.begin():
        await _check_actor(db, scope, fresh=action in ('approve', 'send'))
        row = await _message(db, scope, id_, lock=True)
        if row['version'] != version or row['phase'] not in ('new', 'draft', 'approved'):
            raise SupportError(409, 'SUPPORT_CHANGED')
        data = scope.read(row)
        if action in ('save', 'suggest'):
            if action == 'suggest':
                topic, answer = suggestion(data['subject'], data['body'])
                if not answer:
                    raise SupportError(409, 'SUPPORT_MANUAL')
                data.update(topic=topic, draft=answer, draft_source='local_guide')
            else:
                data.update(draft=clean_reply(draft), draft_source='owner')
            return await _change(db, scope, row, 'draft', data)
        answer = clean_reply(data['draft'])
        if action == 'approve':
            if row['phase'] != 'draft':
                raise SupportError(409, 'SUPPORT_CHANGED')
            return await _change(db, scope, row, 'approved', data)

        if not scope.box.can_send:
            unavailable()
        if row['phase'] != 'approved' or not (await db.scalar(text(
                "SELECT clock_timestamp() - CAST(:approved AS timestamptz) BETWEEN interval '0' AND interval '30 minutes'"
        ), {'approved': row['approved_at']})):
            raise SupportError(409, 'SUPPORT_APPROVAL_REQUIRED')
        # Never accept To, From, subject, text or a new message ID from the send request.
        outbound_id = '<support.' + id_.hex + '.' + str(version) + '@' + scope.box.address.partition('@')[2] + '>'
        claim = await _change(db, scope, row, 'sending', data)

    # The committed claim is the only permission to contact SMTP. If this
    # process dies, other workers can display uncertain, never claim again.
    try:
        await asyncio.to_thread(mail.deliver, scope.box, data['sender'], data['original_id'],
                                data['subject'], answer, outbound_id)
        final = 'sent'
    except Exception:
        final = 'uncertain'
    async with db.begin():
        # Record the observed outcome even if the actor logged out during
        # transport, then separately recheck rights before returning content.
        updated = await db.execute(text("""
            UPDATE support_messages SET phase=:phase, version=version+1,
              sent_at=CASE WHEN :phase='sent' THEN clock_timestamp() ELSE NULL END
            WHERE id=:id AND owner_id=:owner AND mailbox_key=:key AND version=:version AND phase='sending'
            RETURNING id
        """), dict(id=id_, owner=scope.owner, key=scope.key, phase=final, version=claim['version']))
        if updated.scalar_one_or_none() is None:
            raise SupportError(409, 'SUPPORT_CHANGED')
    return await detail(db, scope, id_)


async def housekeeping(db):
    """Run from an operator timer, separately from any user's browser session."""
    async with db.begin():
        removed = await db.execute(text("""
            DELETE FROM support_messages WHERE id IN (
              SELECT id FROM support_messages WHERE imported_at <= now() - interval '30 days'
              ORDER BY imported_at, id LIMIT 1000 FOR UPDATE SKIP LOCKED)
        """))
    result = dict(deleted=removed.rowcount, imported=0, skipped=0)
    if setting('POLL_ENABLED') == 'true' and setting('ENABLED') == 'true':
        owner = owner_id()
        if not owner:
            unavailable()
        result.update(await sync(db, Scope.configured(owner, '')))
    return result
