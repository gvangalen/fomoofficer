import asyncio

from backend.infrastructure.repositories.bot_repository import BotRepository


class _Result:
    def fetchone(self):
        return (51,)


class _Session:
    def __init__(self):
        self.statements = []

    async def execute(self, statement, params):
        self.statements.append((str(statement), params))
        return _Result()


def test_live_order_intent_freezes_limit_type_exchange_and_pair_before_submission():
    session = _Session()
    repo = BotRepository(session)

    order_id, created = asyncio.run(repo.create_manual_order(
        7, 9, "BTC", "buy", 0.001, 50000,
        status="sending", is_live=True, exchange_name="bitvavo",
        exchange_symbol="BTC/EUR", idempotency_key="intent-1", quote_amount_eur=50,
    ))

    sql, params = session.statements[0]
    assert (order_id, created) == (51, True)
    assert "exchange_symbol" in sql
    assert params["exchange_symbol"] == "BTC/EUR"
    assert params["exchange_name"] == "bitvavo"
    assert params["order_type"] == "limit"
    assert params["execution_environment"] == "live"
    assert params["status"] == "sending"

    asyncio.run(repo.set_exchange_order_details(
        7, 51, "bitvavo", "exchange-51", "BTC/USDT", "unknown_exchange_state",
    ))
    update_sql, _ = session.statements[1]
    assert "exchange_symbol=COALESCE(exchange_symbol,:exchange_symbol)" in update_sql
    assert "exchange_name=COALESCE(exchange_name,:exchange_name)" in update_sql
