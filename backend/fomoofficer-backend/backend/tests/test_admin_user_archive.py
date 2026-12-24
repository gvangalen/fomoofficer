"""Admin cleanup must never delete ownership, trade or QA evidence."""
import asyncio
from datetime import datetime
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI, HTTPException

from backend.api.admin_api import router
from backend.infrastructure.database import get_db
from backend.infrastructure.models import SystemLog
from backend.services.admin_user_service import AdminUserService
from backend.utils.auth_utils import get_current_user


class Result:
    def __init__(self, value=None, rows=None):
        self.value, self.rows = value, rows or []

    def scalars(self):
        return self

    def first(self):
        return self.value

    def scalar(self):
        return self.value

    def mappings(self):
        return self

    def all(self):
        return self.rows


class Session:
    def __init__(self, target=None, busy=False):
        self.target, self.busy = target, busy
        self.statements, self.events = [], []
        self.commits = self.rollbacks = 0

    async def execute(self, statement, params=None):
        sql = str(statement)
        self.statements.append((sql, params))
        if 'FROM users' in sql and 'FOR UPDATE' in sql:
            return Result(self.target)
        if 'FROM exchange_keys' in sql:
            return Result(self.busy)
        return Result()

    def add(self, event):
        self.events.append(event)

    async def commit(self):
        self.commits += 1

    async def rollback(self):
        self.rollbacks += 1


def user(**updates):
    fields = dict(id=19, email='retained-qa@tradamind.example', role='user',
                  is_active=False, ai_preferences={}, admin_archived_at=None,
                  admin_archived_by=None, email_verified_at=datetime(2026, 1, 1))
    fields.update(updates)
    return SimpleNamespace(**fields)


def change(session, *, archived=True, email='retained-qa@tradamind.example'):
    return asyncio.run(AdminUserService(session).set_archived(
        19, actor_id=1, confirm_email=email, archived=archived))


def test_archive_retains_history_and_revokes_credentials_atomically():
    target = user()
    session = Session(target)
    result = change(session)
    assert result['is_active'] is False
    assert result['admin_archived_at'].endswith('+00:00')
    assert target.admin_archived_by == 1
    assert session.commits == 1
    sql = '\n'.join(item[0] for item in session.statements)
    assert 'FOR UPDATE' in sql
    assert 'DELETE' not in sql
    for table in ('auth_refresh_sessions', 'auth_password_reset_tokens', 'auth_email_verification_tokens'):
        assert f'UPDATE {table}' in sql
    assert len(session.events) == 1
    event = session.events[0]
    assert isinstance(event, SystemLog)
    assert event.user_id == 1
    assert event.metadata_json == {'target_user_id': 19, 'action': 'archive'}
    assert target.email not in event.message


@pytest.mark.parametrize('updates,code', [
    ({'id': 19, 'role': 'admin'}, 'ACCOUNT_PROTECTED'),
    ({'is_active': True}, 'ACCOUNT_MUST_BE_BLOCKED'),
    ({'ai_preferences': {'qa_fixture': 'finn_production_qa_v1'}}, 'ACCOUNT_PROTECTED'),
    ({'ai_preferences': {'qa_fixture': 'finn_production_build_v1'}}, 'ACCOUNT_PROTECTED'),
    ({'email': 'finn-protected-build@tradamind.example'}, 'ACCOUNT_PROTECTED'),
    ({'email': 'finn-protected-qa@tradamind.example'}, 'ACCOUNT_PROTECTED'),
])
def test_archive_rejects_protected_or_active_accounts(updates, code):
    session = Session(user(**updates))
    with pytest.raises(HTTPException) as error:
        change(session, email=session.target.email)
    assert error.value.detail['code'] == code
    assert session.commits == 0 and session.rollbacks == 1
    assert len(session.statements) == 1
    assert session.events == []


def test_archive_blocks_self_and_environment_fixture(monkeypatch):
    for key in ('FINN_QA_USER_ID', 'FINN_BUILD_SMOKE_USER_ID'):
        monkeypatch.setenv(key, '019')
        with pytest.raises(HTTPException, match='409'):
            change(Session(user()))
        monkeypatch.delenv(key)
    with pytest.raises(HTTPException):
        asyncio.run(AdminUserService(Session(user())).set_archived(
            19, actor_id=19, confirm_email='retained-qa@tradamind.example', archived=True))


def test_archive_requires_matching_confirmation_and_no_inflight_work():
    for session, email, expected in (
        (Session(user()), 'different@example.com', 'EMAIL_CONFIRMATION_MISMATCH'),
        (Session(user(), busy=True), 'retained-qa@tradamind.example', 'ACCOUNT_HAS_ACTIVE_WORK'),
    ):
        with pytest.raises(HTTPException) as error:
            change(session, email=email)
        assert error.value.detail['code'] == expected
        assert session.commits == 0 and session.events == []
    with pytest.raises(HTTPException) as error:
        change(Session())
    assert error.value.status_code == 404


def test_restore_and_repeated_archive_do_not_enable_account_or_repeat_audit():
    target = user(admin_archived_at=datetime(2026, 1, 1), admin_archived_by=1)
    session = Session(target)
    change(session)
    assert session.commits == 0 and session.events == []
    result = change(session, archived=False)
    assert result == {'id': 19, 'admin_archived_at': None, 'is_active': False}
    assert target.is_active is False and target.admin_archived_by is None
    assert session.events[0].metadata_json['action'] == 'restore'
    assert not any('DELETE' in sql for sql, _ in session.statements)


def test_archived_account_cannot_be_activated_or_promoted():
    for updates in ({'is_active': True}, {'role': 'admin'}, {'ai_plan': 'pro'}):
        session = Session(user(admin_archived_at=datetime(2026, 1, 1)))
        with pytest.raises(HTTPException) as error:
            asyncio.run(AdminUserService(session).update_user_admin(19, updates))
        assert error.value.detail['code'] == 'ACCOUNT_ARCHIVED'
        assert session.commits == 0


@pytest.mark.parametrize('view,expected', [
    ('all', 'u.admin_archived_at IS NULL'),
    ('regular', 'NOT (LOWER(u.email) ~ :test_domains)'),
    ('test', '(LOWER(u.email) ~ :test_domains)'),
    ('archived', 'u.admin_archived_at IS NOT NULL'),
])
def test_filter_is_applied_before_pagination_and_to_count(view, expected):
    session = Session()
    asyncio.run(AdminUserService(session).get_users_page(account_view=view, search='alice', offset=50))
    assert len(session.statements) == 2
    for sql, params in session.statements:
        assert expected in sql
        assert 'alice' not in sql
        assert params['search'] == '%alice%'
    assert session.statements[1][0].index(expected) < session.statements[1][0].index('LIMIT :limit')


@pytest.mark.parametrize('role,status', [('user', 403), ('admin', 200)])
@pytest.mark.parametrize('action', ['archive', 'restore'])
def test_routes_require_admin_and_validate_confirmation(role, status, action):
    app = FastAPI()
    app.include_router(router)
    target = user(admin_archived_at=datetime(2026, 1, 1) if action == 'restore' else None)
    session = Session(target)
    app.dependency_overrides[get_current_user] = lambda: {'id': 1, 'role': role}
    app.dependency_overrides[get_db] = lambda: session

    async def request():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            return await client.post(f'/admin/users/19/{action}', json={'confirm_email': target.email})

    response = asyncio.run(request())
    assert response.status_code == status
    if role == 'user':
        assert session.statements == []


def test_archived_pending_account_cannot_request_new_verification():
    from backend.services.auth_service import AuthService

    target = user(email_verified_at=None, email_verification_blocked_at=None,
                  admin_archived_at=datetime(2026, 1, 1))

    class Repository:
        async def get_by_email(self, email):
            return target

    service = AuthService(Repository())
    sends = []

    async def send(*args, **kwargs):
        sends.append(args)

    service._safe_send_email_verification = send
    request = SimpleNamespace(email=target.email, locale='nl')
    asyncio.run(service.register_user(request))
    asyncio.run(service.resend_email_verification(request))
    assert sends == []


def test_archiving_pending_account_keeps_verification_blocked_after_restore():
    target = user(email_verified_at=None, email_verification_blocked_at=None)
    session = Session(target)
    change(session)
    stamp = target.email_verification_blocked_at
    assert stamp is not None
    change(session, archived=False)
    assert target.is_active is False
    assert target.email_verification_blocked_at == stamp
