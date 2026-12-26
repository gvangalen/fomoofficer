"""Owner-bound lifecycle persistence. Caller owns the existing lifecycle lock0.

No secret-bearing rows are returned to user-facing list DTOs. Connections are
retained as disabled history; old credential generations are never overwritten.
"""
from sqlalchemy import text

from backend.domain.broker_account_identity import execution_adapter,positive_id


class BrokerAccountRepository:
    def __init__(self,session):
        self.session=session

    async def lock_owner(self,user_id):
        positive_id(user_id)
        await self.session.execute(text('SELECT pg_advisory_xact_lock(:user_id,0)'),{'user_id':user_id})

    async def list_accounts(self,user_id):
        positive_id(user_id)
        result=await self.session.execute(text('''
            SELECT a.id AS broker_connection_id,a.broker_name,a.region AS broker_region,
                   a.display_label,a.status,a.account_scope,
                   k.credential_version AS broker_credential_version
            FROM broker_accounts a
            LEFT JOIN exchange_keys k ON k.user_id=a.user_id AND k.broker_connection_id=a.id
                 AND k.is_active IS TRUE AND k.revoked_at IS NULL
            WHERE a.user_id=:user_id
            ORDER BY a.created_at,a.id
        '''),{'user_id':user_id})
        return [dict(row) for row in result.mappings().all()]

    async def unresolved_orders(self,user_id,connection_id=None):
        """Unknown legacy binding/environment blocks lifecycle mutation conservatively."""
        positive_id(user_id)
        if connection_id is not None:positive_id(connection_id)
        result=await self.session.execute(text('''
            SELECT 1 FROM bot_orders
            WHERE user_id=:user_id
              AND (execution_environment='live' OR execution_environment IS NULL)
              AND (CAST(:connection_id AS BIGINT) IS NULL
                   OR broker_connection_id=:connection_id OR broker_connection_id IS NULL)
              AND status IN ('ready','pending','sending','sent','unknown_exchange_state')
            LIMIT 1
        '''),{'user_id':user_id,'connection_id':connection_id})
        return result.first() is not None

    async def create(self,*,user_id,broker_name,region,display_label,api_key,api_secret,api_passphrase=None):
        positive_id(user_id)
        execution_adapter(broker_name,region)
        await self.lock_owner(user_id)
        label=display_label.strip()
        if not label or len(label)>80:raise ValueError('invalid_broker_label')
        result=await self.session.execute(text('''
            INSERT INTO broker_accounts(user_id,broker_name,region,display_label,status)
            VALUES(:user_id,:broker_name,:region,:label,'active') RETURNING id
        '''),{'user_id':user_id,'broker_name':broker_name,'region':region,'label':label})
        connection_id=int(result.scalar_one())
        result=await self.session.execute(text('''
            INSERT INTO exchange_keys(user_id,exchange_name,api_key,api_secret,api_passphrase,
                is_active,broker_connection_id,credential_version)
            VALUES(:user_id,:broker_name,:api_key,:api_secret,:api_passphrase,
                TRUE,:connection_id,1) RETURNING id
        '''),{'user_id':user_id,'broker_name':broker_name,'api_key':api_key,'api_secret':api_secret,
              'api_passphrase':api_passphrase,'connection_id':connection_id})
        return {'broker_connection_id':connection_id,'broker_credential_version':1,
                'broker_credential_id':int(result.scalar_one())}

    async def disable(self,user_id,connection_id):
        positive_id(user_id);positive_id(connection_id)
        await self.lock_owner(user_id)
        result=await self.session.execute(text('''
            SELECT id FROM broker_accounts WHERE user_id=:user_id AND id=:connection_id
            FOR UPDATE
        '''),{'user_id':user_id,'connection_id':connection_id})
        if result.first() is None:return False
        if await self.unresolved_orders(user_id,connection_id):
            raise ValueError('broker_has_unresolved_orders')
        parameters={'user_id':user_id,'connection_id':connection_id}
        await self.session.execute(text('''
            UPDATE bot_configs SET is_active=FALSE
            WHERE user_id=:user_id AND broker_connection_id=:connection_id AND is_live IS TRUE
        '''),parameters)
        await self.session.execute(text('''
            UPDATE exchange_keys SET is_active=FALSE,revoked_at=COALESCE(revoked_at,NOW())
            WHERE user_id=:user_id AND broker_connection_id=:connection_id
        '''),parameters)
        await self.session.execute(text('''
            UPDATE broker_accounts SET status='disabled'
            WHERE user_id=:user_id AND id=:connection_id
        '''),parameters)
        return True
