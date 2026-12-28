"""Owner-initiated broker connections; no credential replacement or account guessing."""
import asyncio
from contextlib import suppress

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from backend.domain.broker_account_identity import BrokerIdentityError,execution_adapter
from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
from backend.services.broker_account_resolver import resolve_broker_credential
from backend.utils.encryption_utils import EncryptionUtils


async def connect_broker(session,*,user_id,broker_name,region,display_label,api_key,api_secret,api_passphrase=None):
    execution_adapter(broker_name,region)
    repo=BrokerAccountRepository(session)
    await repo.lock_owner(user_id)
    accounts=await repo.list_accounts(user_id)
    members=[account for account in accounts if account['status']!='disabled']
    if any(account['status']!='active' or account.get('broker_credential_version') is None
           or (account['broker_name'],account['broker_region']) not in {('bitvavo','eu'),('bybit','eu')}
           for account in members):
        raise HTTPException(409,{'code':'BROKER_CONNECTION_BINDING_REQUIRED',
            'message':'Los de bestaande onduidelijke brokerkoppeling eerst expliciet op.'})
    if any((account['broker_name'],account['broker_region'])==(broker_name,region) for account in members):
        raise HTTPException(409,{'code':'BROKER_CONNECTION_EXISTS',
            'message':'Deze broker is al gekoppeld; er wordt geen tweede rekening aangenomen.'})
    if len(members)>=2:
        raise HTTPException(409,{'code':'BROKER_CONNECTION_LIMIT',
            'message':'Er kunnen maximaal twee verschillende ondersteunde brokerrekeningen worden gekoppeld.'})
    client=None
    try:
        binding=await repo.create(user_id=user_id,broker_name=broker_name,region=region,
            display_label=display_label,api_key=EncryptionUtils.encrypt(api_key),
            api_secret=EncryptionUtils.encrypt(api_secret),
            api_passphrase=EncryptionUtils.encrypt(api_passphrase) if api_passphrase else None)
        credential=await resolve_broker_credential(session,user_id=user_id,
            connection_id=binding['broker_connection_id'],credential_version=binding['broker_credential_version'],
            credential_id=binding['broker_credential_id'])
        client=await credential.open_client()
        balance=await asyncio.wait_for(client.fetch_balance(),timeout=10)
        if not isinstance(balance,dict) or not isinstance(balance.get('total'),dict):
            raise ValueError('broker_balance_unavailable')
        await session.commit()
        return {'status':'success',**credential.identity.public_binding(),'display_label':display_label}
    except IntegrityError:
        await session.rollback()
        raise HTTPException(409,{'code':'BROKER_CONNECTION_EXISTS',
            'message':'Deze broker is al gekoppeld; er wordt geen tweede rekening aangenomen.'}) from None
    except (ValueError,BrokerIdentityError,asyncio.TimeoutError):
        await session.rollback()
        raise HTTPException(400,{'code':'BROKER_CONNECTION_UNVERIFIED',
            'message':'De brokerverbinding kon niet worden gecontroleerd.'}) from None
    except Exception:
        await session.rollback()
        raise HTTPException(400,{'code':'BROKER_CONNECTION_UNVERIFIED',
            'message':'De brokerverbinding kon niet worden gecontroleerd.'}) from None
    finally:
        if client is not None:
            with suppress(Exception):await client.close()


async def disconnect_broker(session,*,user_id,connection_id):
    repo=BrokerAccountRepository(session)
    try:
        disabled=await repo.disable(user_id,connection_id)
        if not disabled:raise HTTPException(404,'Brokerrekening niet beschikbaar.')
        await session.commit()
    except ValueError:
        await session.rollback()
        raise HTTPException(409,{'code':'BROKER_ORDER_UNRESOLVED',
            'message':'Deze rekening heeft nog een open of onzekere Live-order.'}) from None
    return {'status':'success'}
