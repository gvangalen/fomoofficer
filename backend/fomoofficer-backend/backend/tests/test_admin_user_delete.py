import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from pydantic import ValidationError

from backend.api.admin_api import router
from backend.infrastructure.database import get_db
from backend.schemas.admin_schema import AdminUserDeleteRequest
from backend.services.admin_user_delete_service import check_target, quoted, TEST_ADDRESS
from backend.utils.auth_utils import get_current_user


def user(**updates):
    fields = dict(id=19, email='once-used@tradamind.example', role='user', is_active=False, ai_preferences={})
    fields.update(updates)
    return SimpleNamespace(**fields)


@pytest.mark.parametrize('updates,code', [
    ({'role': 'admin'}, 'ACCOUNT_PROTECTED'),
    ({'is_active': True}, 'ACCOUNT_MUST_BE_BLOCKED'),
    ({'email': 'real.person@hotmail.com'}, 'ACCOUNT_NOT_TEST_ADDRESS'),
    ({'email': 'finn-protected-build@tradamind.example'}, 'ACCOUNT_PROTECTED'),
    ({'email': 'finn-protected-qa@tradamind.example'}, 'ACCOUNT_PROTECTED'),
    ({'ai_preferences': {'qa_fixture': 'finn_production_qa_v1'}}, 'ACCOUNT_PROTECTED'),
    ({'ai_preferences': {'qa_fixture': 'finn_production_build_v1'}}, 'ACCOUNT_PROTECTED'),
    ({'ai_preferences': {'finn_temp_qa': {'status': 'active', 'expires_at': 'invalid'}}}, 'ACCOUNT_HAS_ACTIVE_WORK'),
    ({'ai_preferences': {'finn_temp_qa': {'status': 'active', 'expires_at': (datetime.now(timezone.utc)+timedelta(days=1)).isoformat()}}}, 'ACCOUNT_HAS_ACTIVE_WORK'),
])
def test_protected_targets_fail_before_deletion(updates, code):
    target = user(**updates)
    with pytest.raises(HTTPException) as error:
        check_target(target, 1, target.email)
    assert error.value.detail['code'] == code


def test_self_fixture_ids_and_confirmation_are_independently_protected(monkeypatch):
    target = user()
    with pytest.raises(HTTPException):
        check_target(target, 19, target.email)
    for key in ('FINN_QA_USER_ID', 'FINN_BUILD_SMOKE_USER_ID'):
        monkeypatch.setenv(key, '019')
        with pytest.raises(HTTPException):
            check_target(target, 1, target.email)
        monkeypatch.delenv(key)
    with pytest.raises(HTTPException) as error:
        check_target(target, 1, 'other@tradamind.example')
    assert error.value.status_code == 422
    with pytest.raises(HTTPException) as error:
        check_target(None, 1, target.email)
    assert error.value.status_code == 404


@pytest.mark.parametrize('email,expected', [
    ('once@tradamind.example', True), ('once@sub.example', True),
    ('once@fomoofficer.invalid', True), ('once@test', True),
    ('qa-person@hotmail.com', False), ('once@example.com', False),
    ('once@invalid.org', False), ('once@example.com.attacker.org', False),
])
def test_reserved_domain_is_exact_and_not_a_qa_name_guess(email, expected):
    assert bool(TEST_ADDRESS.search(email)) is expected


def test_confirmation_is_strict_and_cannot_be_omitted():
    for body in ({'confirm_email': 'a@test'}, {'confirm_email': 'a@test', 'acknowledge_permanent': False},
                 {'confirm_email': 'a@test', 'acknowledge_permanent': 'true'},
                 {'confirm_email': 'a@test', 'acknowledge_permanent': 1},
                 {'confirm_email': 'a@test', 'acknowledge_permanent': True, 'force': True}):
        with pytest.raises(ValidationError):
            AdminUserDeleteRequest(**body)
    assert AdminUserDeleteRequest(confirm_email='a@test', acknowledge_permanent=True).acknowledge_permanent is True
    assert quoted('a"b') == '"a""b"'


@pytest.mark.parametrize('role,status', [('user', 403), ('admin', 200)])
def test_delete_endpoint_requires_admin_and_explicit_confirmation(monkeypatch, role, status):
    from backend.api import admin_api
    calls = AsyncMock(return_value={'id': 19, 'deleted': True})
    monkeypatch.setattr(admin_api.AdminUserDeleteService, 'delete', calls)
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_user] = lambda: {'id': 1, 'role': role}
    app.dependency_overrides[get_db] = lambda: object()

    async def request():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
            return await client.request('DELETE', '/admin/users/19', json={'confirm_email': 'a@test', 'acknowledge_permanent': True})
    response = asyncio.run(request())
    assert response.status_code == status
    assert calls.await_count == (1 if role == 'admin' else 0)
