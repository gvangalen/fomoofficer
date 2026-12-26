"""Bounded per-account READ projection; no bot equity is added to broker balances.

Connection creation retains its second-account gate until the whole candidate
passes execution/read/recovery validation.
"""
import asyncio
from types import SimpleNamespace
from datetime import datetime,timezone

from backend.domain.broker_account_identity import BrokerIdentityError
from backend.infrastructure.repositories.broker_account_repository import BrokerAccountRepository
from backend.services.broker_account_resolver import resolve_broker_credential
from backend.services.broker_account_aggregation import account_reading,aggregate_accounts
from backend.services.live_portfolio_allocation_service import _read_key_account


async def _read_credential_value(credential,user_id):
    identity=credential.identity
    key=SimpleNamespace(id=identity.connection_id,exchange_name=identity.broker_name,
        api_key=credential.api_key,api_secret=credential.api_secret,
        api_passphrase=credential.api_passphrase)
    return await _read_key_account(key,user_id,client_factory=credential.open_client,identity=identity)


async def read_broker_account(session,*,user_id,connection_id,credential_version):
    credential=await resolve_broker_credential(session,user_id=user_id,
        connection_id=connection_id,credential_version=credential_version)
    identity=credential.identity
    account=await _read_credential_value(credential,user_id)
    # Fresh scalar recheck before publication; key unlink/replacement may have
    # occurred during provider I/O. Never publish under a retired credential.
    current=await resolve_broker_credential(session,user_id=user_id,
        connection_id=connection_id,credential_version=credential_version,
        credential_id=identity.credential_id)
    if current.identity != identity:raise BrokerIdentityError('broker_binding_changed')
    return identity,account


async def read_multi_broker_portfolio(session,*,user_id,include_context=False):
    metadata=await BrokerAccountRepository(session).list_accounts(user_id)
    members=[account for account in metadata if account['status']!='disabled']
    # Unverified legacy accounts remain members with unknown value. Omitting
    # one must never make the other account look like a complete global total.
    if len(members)>2:
        raise BrokerIdentityError('broker_account_membership_unsupported')
    identities=[];readings=[];raw_accounts={};prepared={}
    # Resolve serially on this SQLAlchemy session; only provider I/O runs in
    # parallel. Never issue concurrent commands on one async database session.
    for account in members:
        if account['status']=='active' and type(account['broker_credential_version']) is int:
            try:
                credential=await resolve_broker_credential(session,user_id=user_id,
                    connection_id=account['broker_connection_id'],credential_version=account['broker_credential_version'])
                prepared[account['broker_connection_id']]=credential
            except BrokerIdentityError:pass
    results=await asyncio.gather(*[_read_credential_value(value,user_id) for value in prepared.values()],return_exceptions=True)
    fetched=dict(zip(prepared,results))
    for account in members:
        unavailable={'broker_connection_id':account['broker_connection_id'],
            'broker_credential_version':account['broker_credential_version'],
            'broker_name':account['broker_name'],'broker_region':account['broker_region'],
            'broker_account_scope':account['account_scope'],
            'display_label':account['display_label'],'environment':'live','currency':'EUR',
            'status':'incomplete','cash_eur':None,'position_value_eur':None,
            'equity_eur':None,'holdings':[],'as_of':None}
        if account['status']!='active' or type(account['broker_credential_version']) is not int:
            readings.append(unavailable)
            continue
        credential=prepared.get(account['broker_connection_id'])
        if credential is None:
            readings.append(unavailable);continue
        try:
            current=await resolve_broker_credential(session,user_id=user_id,
                connection_id=credential.identity.connection_id,
                credential_version=credential.identity.credential_version,
                credential_id=credential.identity.credential_id)
            if current.identity!=credential.identity:raise BrokerIdentityError('broker_binding_changed')
        except BrokerIdentityError:
            readings.append(unavailable);continue
        identity=credential.identity
        raw=fetched.get(identity.connection_id)
        if not isinstance(raw,dict):raw=None
        identities.append(identity)
        raw_accounts[identity.connection_id]=raw
        reading=account_reading(identity,raw,now=datetime.now(timezone.utc))
        reading['display_label']=account['display_label']
        readings.append(reading)
    current=await BrokerAccountRepository(session).list_accounts(user_id)
    membership=lambda accounts:{(a['broker_connection_id'],a['broker_credential_version'],a['status'])
                                for a in accounts if a['status']!='disabled'}
    if membership(current)!=membership(metadata):raise BrokerIdentityError('broker_binding_changed')
    if len(identities)!=len(members):
        combined={'environment':'live','currency':'EUR','status':'incomplete',
            'account_count':len(members),'complete_account_count':sum(r['status']=='complete' for r in readings),
            'total_equity':None,'cash_balance':None,'current_position_value':None,
            'result_eur':None,'as_of':None,'holdings':[]}
    else:
        combined=aggregate_accounts(user_id=user_id,identities=identities,readings=readings)
    result={'accounts':readings,'combined':combined}
    if include_context:result['_raw_accounts']=raw_accounts
    return result
