"""Read-only broker cutover health; partial/unknown state never permits rollback."""
from backend.utils.db import get_db_connection

# A rollback target must explicitly implement this persisted identity contract.
BROKER_ACCOUNT_SCHEMA_CONTRACT = 1
COLUMNS = {
    'broker_accounts': {'id', 'user_id', 'broker_name', 'region', 'account_scope', 'status'},
    'exchange_keys': {'broker_connection_id', 'credential_version', 'revoked_at'},
    'bot_configs': {'broker_connection_id', 'broker_credential_version'},
    'bot_orders': {'broker_connection_id', 'broker_credential_version', 'broker_credential_id', 'broker_region'},
    'live_manual_order_preflights': {'broker_connection_id', 'broker_credential_version', 'broker_credential_id', 'broker_region'},
    'live_portfolio_cash_allocations': {'broker_connection_id', 'broker_credential_version'},
}
CONSTRAINTS = {
    'exchange_keys': {'fk_exchange_keys_broker_owner', 'fk_exchange_keys_broker_name', 'ck_exchange_keys_epoch', 'ck_exchange_keys_not_revoked_active'},
    'bot_configs': {'fk_bot_broker_epoch', 'ck_bot_broker_environment', 'ck_live_bot_active_binding'},
    'bot_orders': {'fk_order_broker_epoch', 'fk_order_broker_region', 'ck_order_broker_binding'},
    'live_manual_order_preflights': {'fk_preflight_broker_epoch', 'fk_preflight_broker_region', 'ck_preflight_broker_binding'},
    'live_portfolio_cash_allocations': {'fk_allocation_broker_epoch', 'ck_allocation_broker_binding'},
}
TRIGGERS = {
    'broker_accounts': 'broker_account_identity_immutable',
    'exchange_keys': 'broker_credential_generation_immutable',
    'bot_orders': 'live_order_broker_binding_immutable',
    'live_manual_order_preflights': 'live_preflight_broker_binding_immutable',
}


def schema_state(conn):
    with conn.cursor() as cur:
        found = {}
        for table in COLUMNS:
            cur.execute('SELECT attname FROM pg_attribute WHERE attrelid=to_regclass(%s) AND attnum>0 AND NOT attisdropped', (table,))
            found[table] = {r[0] for r in cur.fetchall()}
        cur.execute("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid=to_regclass('broker_account_performance_cache') AND contype='p'")
        cache_identity = cur.fetchone() == ('PRIMARY KEY (user_id, connection_id, connection_fingerprint)',)
        artifacts = cache_identity or bool(found['broker_accounts']) or any(found[t] & names for t, names in COLUMNS.items() if t != 'broker_accounts')
        if not artifacts:
            return 'legacy'
        if any(not names <= found[t] for t, names in COLUMNS.items()):
            return 'incomplete'
        for table, names in CONSTRAINTS.items():
            cur.execute('SELECT conname FROM pg_constraint WHERE conrelid=to_regclass(%s) AND convalidated', (table,))
            if not names <= {r[0] for r in cur.fetchall()}:
                return 'incomplete'
        for table, name in TRIGGERS.items():
            cur.execute("SELECT 1 FROM pg_trigger WHERE tgrelid=to_regclass(%s) AND tgname=%s AND tgenabled IN ('O','A') AND NOT tgisinternal", (table, name))
            if cur.fetchone() is None:
                return 'incomplete'
        for name in ('ux_broker_accounts_active_provider_region', 'ux_exchange_credentials_owner_epoch',
                     'ux_exchange_credentials_owner_identity', 'ux_exchange_credentials_one_active'):
            cur.execute('SELECT 1 FROM pg_index WHERE indexrelid=to_regclass(%s) AND indisunique AND indisvalid AND indisready', (name,))
            if cur.fetchone() is None:
                return 'incomplete'
        if not cache_identity:
            return 'incomplete'
        return 'current'


def main():
    conn = get_db_connection()
    if conn is None:
        raise RuntimeError('broker_schema_database_unavailable')
    try:
        conn.set_session(readonly=True)
        print(schema_state(conn))
    finally:
        conn.close()


if __name__ == '__main__':
    main()
