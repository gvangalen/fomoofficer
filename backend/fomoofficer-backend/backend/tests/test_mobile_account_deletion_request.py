import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend.api.auth_api import request_account_deletion
from backend.schemas.auth_schema import AccountDeletionRequest
from backend.services.auth_service import AuthService
from backend.utils.auth_utils import hash_password


def test_deletion_request_requires_password_and_is_idempotent():
    user = SimpleNamespace(
        id=42, role="user", is_active=True,
        password_hash=hash_password("correct-password"), deletion_requested_at=None,
    )
    repository = SimpleNamespace(
        get_by_id_for_update=AsyncMock(return_value=user),
        db=SimpleNamespace(commit=AsyncMock()),
    )
    service = AuthService(repository)

    with pytest.raises(ValueError):
        asyncio.run(service.request_account_deletion(42, "wrong-password"))
    assert user.deletion_requested_at is None
    repository.db.commit.assert_not_awaited()

    first = asyncio.run(service.request_account_deletion(42, "correct-password"))
    second = asyncio.run(service.request_account_deletion(42, "correct-password"))
    assert isinstance(first, datetime)
    assert second == first
    repository.db.commit.assert_awaited_once()


def test_deletion_request_rejects_non_customer_role():
    user = SimpleNamespace(
        id=42, role="admin", is_active=True,
        password_hash=hash_password("correct-password"), deletion_requested_at=None,
    )
    repository = SimpleNamespace(
        get_by_id_for_update=AsyncMock(return_value=user),
        db=SimpleNamespace(commit=AsyncMock()),
    )
    with pytest.raises(ValueError):
        asyncio.run(AuthService(repository).request_account_deletion(42, "correct-password"))
    repository.db.commit.assert_not_awaited()


def test_deletion_route_rejects_cookie_only_and_missing_confirmation():
    service = SimpleNamespace(request_account_deletion=AsyncMock())
    cookie_request = Request({
        "type": "http", "method": "POST", "path": "/api/auth/account-deletion/request",
        "headers": [(b"cookie", b"access_token=secret")],
    })
    with pytest.raises(HTTPException) as cookie_error:
        asyncio.run(request_account_deletion(
            AccountDeletionRequest(password="example", confirmation="DELETE"),
            cookie_request, {"id": 42}, service,
        ))
    assert cookie_error.value.status_code == 403

    bearer_request = Request({
        "type": "http", "method": "POST", "path": "/api/auth/account-deletion/request",
        "headers": [(b"authorization", b"Bearer example")],
    })
    with pytest.raises(HTTPException) as confirmation_error:
        asyncio.run(request_account_deletion(
            AccountDeletionRequest(password="example", confirmation="WRONG"),
            bearer_request, {"id": 42}, service,
        ))
    assert confirmation_error.value.status_code == 400
    service.request_account_deletion.assert_not_awaited()


def test_deletion_route_records_authenticated_bearer_request():
    requested_at = datetime(2026, 12, 9, 12, 0)
    service = SimpleNamespace(request_account_deletion=AsyncMock(return_value=requested_at))
    bearer_request = Request({
        "type": "http", "method": "POST", "path": "/api/auth/account-deletion/request",
        "headers": [(b"authorization", b"Bearer example")],
    })

    result = asyncio.run(request_account_deletion(
        AccountDeletionRequest(password="correct-password", confirmation="DELETE"),
        bearer_request, {"id": 73}, service,
    ))

    assert result == {"success": True, "status": "requested", "requested_at": "2026-12-09T12:00:00"}
    service.request_account_deletion.assert_awaited_once_with(73, "correct-password")
