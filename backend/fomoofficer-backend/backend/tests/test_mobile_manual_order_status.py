"""Recovery must read only the authenticated owner's existing order identity."""
import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
from backend.api.bot_api import read_manual_order_status

def test_manual_status_is_owner_and_bot_scoped_and_has_no_broker_io():
    lookup = AsyncMock(return_value={"id": 71, "bot_id": 9, "status": "filled", "exchange_order_id": "private"})
    service = SimpleNamespace(repository=SimpleNamespace(get_manual_order_by_idempotency_key=lookup))
    result = asyncio.run(read_manual_order_status(bot_id=9, idempotency_key="mobile-intent-123", current_user={"id": 42}, service=service))
    lookup.assert_awaited_once_with(42, "mobile-intent-123")
    assert result == {"found": True, "status": "filled", "order_id": 71}

@pytest.mark.parametrize("order", [None, {"id": 71, "bot_id": 10, "status": "filled"}])
def test_absence_or_wrong_bot_cannot_unlock_unknown_order(order):
    service = SimpleNamespace(repository=SimpleNamespace(get_manual_order_by_idempotency_key=AsyncMock(return_value=order)))
    assert asyncio.run(read_manual_order_status(bot_id=9, idempotency_key="mobile-intent-123", current_user={"id": 42}, service=service)) == {"found": False, "status": "unresolved", "order_id": None}
