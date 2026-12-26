import logging
from fastapi import APIRouter, Depends, HTTPException, Response, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from backend.infrastructure.database import get_db
from backend.utils.auth_utils import get_current_user
from backend.utils.rate_limit import SharedRateLimiter, client_ip
from backend.schemas.exchange_schema import ExchangeKeySchema, ExchangeBalanceResponse, ExchangeStatusResponse, BrokerConnectionCreate

router = APIRouter(prefix="/exchange", tags=["Exchange"])
logger = logging.getLogger(__name__)
_connection_write_limiter=SharedRateLimiter(6,60,"broker-connection-write")


def _limit_connection_write(request,user_id):
    _connection_write_limiter.check_rate_limit(f"owner:{user_id}")
    address=client_ip(request)
    if address not in {"127.0.0.1","::1","localhost"}:
        _connection_write_limiter.check_rate_limit(f"ip:{address}",limit=20)



async def _has_unresolved_live_orders(db: AsyncSession, user_id: int, exchange_name: str) -> bool:
    result = await db.execute(text("""
        SELECT 1 FROM bot_orders
        WHERE user_id=:user_id AND execution_environment='live'
          AND (exchange_name=:exchange_name OR exchange_name IS NULL)
          AND status IN ('ready', 'pending', 'sending', 'sent', 'unknown_exchange_state')
        LIMIT 1
    """), {"user_id": user_id, "exchange_name": exchange_name})
    return result.first() is not None

@router.get("/status", response_model=List[ExchangeStatusResponse])
async def get_exchange_status(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
    accounts=await BrokerAccountRepository(db).list_accounts(current_user["id"])
    return [{"exchange":a["broker_name"],"is_connected":a["status"]=="active" and a["broker_credential_version"] is not None,
             "message":None if a["status"]=="active" else "Rekening controleren",
             "broker_connection_id":a["broker_connection_id"],"broker_credential_version":a["broker_credential_version"],
             "broker_region":a["broker_region"],"display_label":a["display_label"],"status":a["status"]}
            for a in accounts if a["status"]!="disabled"]

@router.post("/keys")
async def save_exchange_keys(
    payload: ExchangeKeySchema,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Old clients may not replace an account's credentials by broker name.
    # The account-ID flow preserves old generations and requires explicit choice.
    raise HTTPException(409,{"code":"BROKER_CONNECTION_ID_REQUIRED",
        "message":"Gebruik de nieuwe brokerkoppeling met een expliciete rekeningkeuze."})

@router.get("/balances", response_model=List[ExchangeBalanceResponse])
async def get_exchange_balances(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    from backend.services.multi_broker_portfolio_service import read_multi_broker_portfolio
    context=await read_multi_broker_portfolio(db,user_id=current_user["id"],include_context=True)
    results=[]
    for reading in context["accounts"]:
        raw=context.get("_raw_accounts",{}).get(reading["broker_connection_id"]) or {}
        totals=dict(raw.get("positions") or {})
        if raw.get("total_eur") is not None:totals["EUR"]=raw["total_eur"]
        free={"EUR":raw["cash_eur"]} if raw.get("cash_eur") is not None else {}
        used=({"EUR":raw["total_eur"]-raw["cash_eur"]}
              if raw.get("total_eur") is not None and raw.get("cash_eur") is not None else {})
        results.append({"exchange":reading["broker_name"],"total":totals,"free":free,"used":used,
            "total_eur":reading["equity_eur"],"broker_connection_id":reading["broker_connection_id"],
            "broker_credential_version":reading["broker_credential_version"],"broker_region":reading["broker_region"],
            "status":reading["status"],"display_label":reading["display_label"]})
    return results

@router.delete("/keys/{exchange_name}")
async def delete_exchange_keys(
    exchange_name: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # The legacy URL remains safe only when its broker identifies exactly
    # one current owner account. It never picks the first matching key.
    from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
    from backend.services.broker_connection_service import disconnect_broker
    user_id=current_user["id"]
    await db.execute(text("SELECT pg_advisory_xact_lock(:user_id,0)"),{"user_id":user_id})
    if await _has_unresolved_live_orders(db,user_id,exchange_name):
        raise HTTPException(409,"Deze broker heeft nog een open of onzekere Live-order.")
    accounts=await BrokerAccountRepository(db).list_accounts(user_id)
    matching=[a for a in accounts if a["broker_name"]==exchange_name and a["status"]!="disabled"]
    if len(matching)!=1:
        raise HTTPException(409,"Kies de brokerrekening expliciet om deze te ontkoppelen.")
    return await disconnect_broker(db,user_id=user_id,connection_id=matching[0]["broker_connection_id"])


# Account-aware entry points. The connection service retains its second-account
# gate until every execution/read/recovery consumer is converted and reviewed.
@router.get('/connections')
async def list_broker_connections(
    response: Response,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
    response.headers['Cache-Control']='private, no-store'
    return {'accounts':await BrokerAccountRepository(db).list_accounts(current_user['id'])}


@router.post('/connections')
async def create_broker_connection(
    payload: BrokerConnectionCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from backend.services.broker_connection_service import connect_broker
    _limit_connection_write(request,current_user['id'])
    return await connect_broker(db,user_id=current_user['id'],broker_name=payload.broker_name,
        region=payload.region,display_label=payload.display_label,
        api_key=payload.api_key.get_secret_value(),api_secret=payload.api_secret.get_secret_value(),
        api_passphrase=payload.api_passphrase.get_secret_value() if payload.api_passphrase else None)


@router.delete('/connections/{connection_id}')
async def disconnect_broker_connection(
    connection_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from backend.services.broker_connection_service import disconnect_broker
    from backend.domain.broker_account_identity import BrokerIdentityError
    _limit_connection_write(request,current_user['id'])
    try:
        return await disconnect_broker(db,user_id=current_user['id'],connection_id=connection_id)
    except BrokerIdentityError:
        raise HTTPException(404,'Brokerrekening niet beschikbaar.') from None


@router.get('/connections/portfolio/overview')
async def broker_connections_portfolio(
    response: Response,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from backend.services.multi_broker_portfolio_service import read_multi_broker_portfolio
    from backend.domain.broker_account_identity import BrokerIdentityError
    response.headers['Cache-Control']='private, no-store'
    try:
        return await read_multi_broker_portfolio(db,user_id=current_user['id'])
    except BrokerIdentityError:
        raise HTTPException(409,{'code':'BROKER_MEMBERSHIP_CHANGED',
            'message':'De brokerkoppelingen zijn gewijzigd; ververs het overzicht.'}) from None


@router.get('/connections/{connection_id}/history')
async def broker_connection_history(
    connection_id: int,credential_version: int,bucket: str='1h',limit: int=500,
    response: Response=None,current_user: dict=Depends(get_current_user),db: AsyncSession=Depends(get_db),
):
    from backend.services.live_portfolio_history_service import read_broker_history
    from backend.domain.broker_account_identity import BrokerIdentityError
    if response is not None:response.headers['Cache-Control']='private, no-store'
    try:
        return await read_broker_history(db,user_id=current_user['id'],connection_id=connection_id,
            credential_version=credential_version,bucket=bucket,limit=limit)
    except BrokerIdentityError:
        raise HTTPException(404,'Brokerrekening niet beschikbaar.') from None
    except ValueError:
        raise HTTPException(422,'Ongeldige historieperiode.') from None
