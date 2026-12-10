import asyncio
from pathlib import Path

import pytest

from backend.infrastructure.repositories.bot_repository import BotRepository


class _MappingResult:
    def __init__(self, value):
        self.value = value

    def mappings(self):
        return self

    def first(self):
        return self.value


class _ContextSession:
    def __init__(self, value):
        self.value = value
        self.calls = []

    async def execute(self, query, params):
        self.calls.append((str(query), params))
        return _MappingResult(self.value)


def test_exact_live_context_hash_is_owner_bound_and_changes_with_any_parent():
    base = {
        "bot": {"id": 9, "user_id": 7, "budget_max_order_eur": 100},
        "strategy": {"id": 12, "user_id": 7, "entry": {"price": 50}},
        "setup": {"id": 13, "user_id": 7, "condition": "confirmed"},
        "market": {"id": 14, "quote_currency": "EUR", "is_active": True},
    }
    first_session = _ContextSession(base)
    first = asyncio.run(BotRepository(first_session).exact_live_order_context_hash(7, 9))
    sql, params = first_session.calls[0]
    assert params == {"user_id": 7, "bot_id": 9}
    assert "s.user_id=b.user_id" in sql and "st.user_id=b.user_id" in sql
    assert "s.market_id=b.market_id" in sql and "st.market_id=b.market_id" in sql
    assert len(first) == 64

    for changed in (
        {**base, "bot": {**base["bot"], "budget_max_order_eur": 101}},
        {**base, "strategy": {**base["strategy"], "entry": {"price": 51}}},
        {**base, "setup": {**base["setup"], "condition": "revised"}},
        {**base, "market": {**base["market"], "is_active": False}},
    ):
        assert asyncio.run(BotRepository(_ContextSession(changed)).exact_live_order_context_hash(7, 9)) != first


def test_exact_live_context_without_all_owner_bound_parents_fails_closed():
    with pytest.raises(LookupError, match="exact_live_order_context_missing"):
        asyncio.run(BotRepository(_ContextSession(None)).exact_live_order_context_hash(7, 9))


def test_preflight_table_is_migrated_before_backend_start():
    root = Path(__file__).resolve().parents[4]
    migration_name = "2026_12_11_live_manual_order_preflight.py"
    migration = (root / "backend/fomoofficer-backend/backend/scripts/migrations" / migration_name).read_text()
    deploy = (root / "ops/deploy/deploy_env.sh").read_text()
    assert "CREATE TABLE IF NOT EXISTS live_manual_order_preflights" in migration
    assert "user_id INTEGER NOT NULL REFERENCES users(id)" in migration
    assert "expires_at TIMESTAMPTZ NOT NULL" in migration
    assert deploy.index(f"run_migration backend/scripts/migrations/{migration_name}") < deploy.index(
        "advance_deploy_step 'schema_health'"
    )
