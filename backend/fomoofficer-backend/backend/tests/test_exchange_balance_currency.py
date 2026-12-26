import asyncio

from backend.api import exchange_api


def test_shared_exchange_balance_never_labels_usdt_as_eur(monkeypatch):
    # Exercise the actual compatibility projection. Account valuation may value
    # USDT only with verified EUR evidence, never by assuming its amount is EUR.
    seen = []
    account = {"broker_connection_id": 21, "broker_credential_version": 1,
               "broker_name": "bitvavo", "broker_region": "eu", "display_label": "Synthetic",
               "status": "partial", "equity_eur": None}
    raw = {"positions": {"USDT": 25}, "total_eur": 100, "cash_eur": 100}

    async def read(_db, *, user_id, include_context):
        seen.append((user_id, include_context))
        return {"accounts": [dict(account)], "_raw_accounts": {21: dict(raw)}}
    monkeypatch.setattr("backend.services.multi_broker_portfolio_service.read_multi_broker_portfolio", read)

    mixed = asyncio.run(exchange_api.get_exchange_balances(current_user={"id": 17}, db=object()))
    assert seen == [(17, True)]
    assert mixed[0]["total_eur"] is None
    assert mixed[0]["total"] == {"EUR": 100, "USDT": 25}
    assert mixed[0]["broker_connection_id"] == 21

    raw["positions"] = {}
    account.update(status="complete", equity_eur=100)
    eur_only = asyncio.run(exchange_api.get_exchange_balances(current_user={"id": 17}, db=object()))
    assert seen == [(17, True), (17, True)]
    assert eur_only[0]["total_eur"] == 100
    assert eur_only[0]["total"] == {"EUR": 100}
