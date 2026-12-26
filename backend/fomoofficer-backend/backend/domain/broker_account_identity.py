"""Execution identity is independent from market-data venue and encrypted material.

No network, credential selection fallback or secret-bearing public DTOs here.
"""
from dataclasses import dataclass
from typing import Mapping


class BrokerIdentityError(ValueError):
    pass


def positive_id(value) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise BrokerIdentityError('broker_identity_unavailable')
    return value


def execution_adapter(broker_name: str, region: str) -> str:
    adapters = {('bitvavo', 'eu'): 'bitvavo', ('bybit', 'eu'): 'bybiteu'}
    try:
        return adapters[(broker_name, region)]
    except (KeyError, TypeError):
        raise BrokerIdentityError('broker_region_unsupported') from None


@dataclass(frozen=True)
class BrokerAccountIdentity:
    user_id: int
    connection_id: int
    credential_id: int
    credential_version: int
    broker_name: str
    region: str
    account_scope: str = 'spot'

    def __post_init__(self):
        for value in (self.user_id, self.connection_id, self.credential_id, self.credential_version):
            positive_id(value)
        execution_adapter(self.broker_name, self.region)
        if self.account_scope != 'spot':
            raise BrokerIdentityError('broker_scope_unsupported')

    def public_binding(self) -> dict:
        return {'broker_connection_id': self.connection_id,
                'broker_credential_version': self.credential_version,
                'broker_name': self.broker_name, 'broker_region': self.region,
                'broker_account_scope': self.account_scope}

    def persisted_binding(self) -> dict:
        return {**self.public_binding(), 'broker_credential_id': self.credential_id}

    def require_bot(self, bot: Mapping) -> None:
        for name in ('user_id', 'broker_connection_id', 'broker_credential_version'):
            positive_id(bot.get(name))
        if (bot.get('is_live') is not True
                or bot.get('user_id') != self.user_id
                or bot.get('broker_connection_id') != self.connection_id
                or bot.get('broker_credential_version') != self.credential_version):
            raise BrokerIdentityError('broker_binding_changed')

    def require_order(self, order: Mapping) -> None:
        for name in ('user_id', 'broker_connection_id', 'broker_credential_id', 'broker_credential_version'):
            positive_id(order.get(name))
        if (order.get('user_id') != self.user_id
                or order.get('execution_environment') != 'live'
                or order.get('broker_connection_id') != self.connection_id
                or order.get('broker_credential_version') != self.credential_version
                or order.get('broker_credential_id') != self.credential_id
                or order.get('broker_region') != self.region
                or order.get('exchange_name') != self.broker_name):
            raise BrokerIdentityError('broker_binding_changed')
