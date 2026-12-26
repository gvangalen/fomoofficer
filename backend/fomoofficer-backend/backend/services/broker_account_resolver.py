"""One owner-bound credential snapshot; never select by broker name or default.

This additive resolver does not enable multi-account writes or change old routes.
Callers must hold the existing owner lifecycle lock when resolving execution or
publishing results. The returned credential material stays server-side.
"""
from dataclasses import dataclass, field

from sqlalchemy import text

from backend.domain.broker_account_identity import (
    BrokerAccountIdentity, BrokerIdentityError, execution_adapter, positive_id,
)
from backend.services.exchange_service import ExchangeService


@dataclass(frozen=True)
class BrokerCredentialSnapshot:
    identity: BrokerAccountIdentity
    api_key: str = field(repr=False)
    api_secret: str = field(repr=False)
    api_passphrase: str | None = field(default=None, repr=False)

    async def open_client(self):
        """Use the pinned EU adapter, never a caller URL or global fallback."""
        adapter = execution_adapter(self.identity.broker_name, self.identity.region)
        client = await ExchangeService.get_client(
            adapter, self.api_key, self.api_secret, self.api_passphrase,
        )
        try:
            if str(client.id) != adapter:
                raise BrokerIdentityError('broker_adapter_mismatch')
            if adapter == 'bybiteu':
                if (client.hostname != 'bybit.eu'
                        or client.options.get('defaultType') != 'spot'
                        or client.options.get('mica') is not True):
                    raise BrokerIdentityError('broker_adapter_mismatch')
                api_urls = client.urls.get('api')
                if not isinstance(api_urls, dict) or not api_urls:
                    raise BrokerIdentityError('broker_adapter_mismatch')
                if any(not isinstance(url, str)
                       or url.replace('{hostname}', client.hostname) != 'https://api.bybit.eu'
                       for url in api_urls.values()):
                    raise BrokerIdentityError('broker_adapter_mismatch')
            return client
        except Exception:
            await client.close()
            raise


def credential_snapshot(row) -> BrokerCredentialSnapshot:
    """No provider errors, key material or account labels enter failure messages."""
    identity = BrokerAccountIdentity(
        user_id=row['user_id'], connection_id=row['broker_connection_id'],
        credential_id=row['credential_id'], credential_version=row['credential_version'],
        broker_name=row['broker_name'], region=row['region'], account_scope=row['account_scope'],
    )
    if row['status'] != 'active' or row['is_active'] is not True or row['revoked_at'] is not None:
        raise BrokerIdentityError('broker_connection_unavailable')
    if (not isinstance(row['api_key'], str) or not row['api_key']
            or not isinstance(row['api_secret'], str) or not row['api_secret']):
        raise BrokerIdentityError('broker_connection_unavailable')
    return BrokerCredentialSnapshot(identity, row['api_key'], row['api_secret'], row['api_passphrase'])


async def resolve_broker_credential(
    session, *, user_id: int, connection_id: int, credential_version: int,
    credential_id: int | None = None,
) -> BrokerCredentialSnapshot:
    for value in (user_id, connection_id, credential_version):
        positive_id(value)
    if credential_id is not None:
        positive_id(credential_id)
    result = await session.execute(text('''
        SELECT a.user_id,a.id AS broker_connection_id,a.broker_name,a.region,
               a.account_scope,a.status,k.id AS credential_id,k.credential_version,
               k.is_active,k.revoked_at,k.api_key,k.api_secret,k.api_passphrase
        FROM broker_accounts a
        JOIN exchange_keys k ON k.user_id=a.user_id AND k.broker_connection_id=a.id
        WHERE a.user_id=:user_id AND a.id=:connection_id
          AND k.credential_version=:credential_version
          AND (CAST(:credential_id AS INTEGER) IS NULL OR k.id=:credential_id)
          AND a.status='active' AND k.is_active IS TRUE AND k.revoked_at IS NULL
    '''), {'user_id':user_id,'connection_id':connection_id,
           'credential_version':credential_version,'credential_id':credential_id})
    rows = result.mappings().all()
    if len(rows) != 1:
        raise BrokerIdentityError('broker_connection_unavailable')
    return credential_snapshot(rows[0])
