"""Read-only broker cutover health; partial/unknown state never permits rollback."""
import hashlib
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
# Canonical migration catalog definitions; unknown versions fail closed.
EXPECTED_CONSTRAINTS = {'bot_configs': {'ck_bot_broker_environment': 'CHECK ((((broker_connection_id IS NULL) AND '
                                              '(broker_credential_version IS NULL)) OR ((is_live '
                                              'IS TRUE) AND (broker_connection_id IS NOT NULL) AND '
                                              '(broker_credential_version IS NOT NULL) AND '
                                              '(broker_credential_version > 0))))',
                 'ck_live_bot_active_binding': 'CHECK (((NOT ((is_live IS TRUE) AND (is_active IS '
                                               'TRUE))) OR ((broker_connection_id IS NOT NULL) AND '
                                               '(broker_credential_version IS NOT NULL) AND '
                                               '(broker_credential_version > 0))))',
                 'fk_bot_broker_epoch': 'FOREIGN KEY (user_id, broker_connection_id, '
                                        'broker_credential_version) REFERENCES '
                                        'exchange_keys(user_id, broker_connection_id, '
                                        'credential_version)'},
 'bot_orders': {'ck_order_broker_binding': 'CHECK ((((broker_connection_id IS NULL) AND '
                                           '(broker_credential_version IS NULL) AND '
                                           '(broker_credential_id IS NULL) AND (broker_region IS '
                                           'NULL)) OR ((NOT (execution_environment IS DISTINCT '
                                           "FROM 'live'::text)) AND (broker_connection_id IS NOT "
                                           'NULL) AND (broker_credential_version IS NOT NULL) AND '
                                           '(broker_credential_version > 0) AND '
                                           '(broker_credential_id IS NOT NULL) AND (broker_region '
                                           'IS NOT NULL) AND (exchange_name IS NOT NULL))))',
                'fk_order_broker_epoch': 'FOREIGN KEY (user_id, broker_connection_id, '
                                         'broker_credential_version, broker_credential_id) '
                                         'REFERENCES exchange_keys(user_id, broker_connection_id, '
                                         'credential_version, id)',
                'fk_order_broker_region': 'FOREIGN KEY (user_id, broker_connection_id, '
                                          'exchange_name, broker_region) REFERENCES '
                                          'broker_accounts(user_id, id, broker_name, region)'},
 'exchange_keys': {'ck_exchange_keys_epoch': 'CHECK (((broker_connection_id IS NOT NULL) AND '
                                             '(credential_version IS NOT NULL) AND '
                                             '(credential_version > 0)))',
                   'ck_exchange_keys_not_revoked_active': 'CHECK (((is_active IS NOT TRUE) OR '
                                                          '(revoked_at IS NULL)))',
                   'fk_exchange_keys_broker_name': 'FOREIGN KEY (user_id, broker_connection_id, '
                                                   'exchange_name) REFERENCES '
                                                   'broker_accounts(user_id, id, broker_name)',
                   'fk_exchange_keys_broker_owner': 'FOREIGN KEY (user_id, broker_connection_id) '
                                                    'REFERENCES broker_accounts(user_id, id)'},
 'live_manual_order_preflights': {'ck_preflight_broker_binding': 'CHECK ((((broker_connection_id '
                                                                 'IS NULL) AND '
                                                                 '(broker_credential_version IS '
                                                                 'NULL) AND (broker_credential_id '
                                                                 'IS NULL) AND (broker_region IS '
                                                                 'NULL)) OR ((broker_connection_id '
                                                                 'IS NOT NULL) AND '
                                                                 '(broker_credential_version IS '
                                                                 'NOT NULL) AND '
                                                                 '(broker_credential_version > 0) '
                                                                 'AND (broker_credential_id IS NOT '
                                                                 'NULL) AND (broker_region IS NOT '
                                                                 'NULL))))',
                                  'fk_preflight_broker_epoch': 'FOREIGN KEY (user_id, '
                                                               'broker_connection_id, '
                                                               'broker_credential_version, '
                                                               'broker_credential_id) REFERENCES '
                                                               'exchange_keys(user_id, '
                                                               'broker_connection_id, '
                                                               'credential_version, id)',
                                  'fk_preflight_broker_region': 'FOREIGN KEY (user_id, '
                                                                'broker_connection_id, '
                                                                'broker_region) REFERENCES '
                                                                'broker_accounts(user_id, id, '
                                                                'region)'},
 'live_portfolio_cash_allocations': {'ck_allocation_broker_binding': 'CHECK '
                                                                     '((((broker_connection_id IS '
                                                                     'NULL) AND '
                                                                     '(broker_credential_version '
                                                                     'IS NULL)) OR '
                                                                     '((broker_connection_id IS '
                                                                     'NOT NULL) AND '
                                                                     '(broker_credential_version '
                                                                     'IS NOT NULL) AND '
                                                                     '(broker_credential_version > '
                                                                     '0))))',
                                     'fk_allocation_broker_epoch': 'FOREIGN KEY (user_id, '
                                                                   'broker_connection_id, '
                                                                   'broker_credential_version) '
                                                                   'REFERENCES '
                                                                   'exchange_keys(user_id, '
                                                                   'broker_connection_id, '
                                                                   'credential_version)'}}
INDEXES = {
    "ux_broker_accounts_active_provider_region": ("broker_accounts", ["user_id", "broker_name", "region"], "(status = 'active'::text)"),
    "ux_exchange_credentials_owner_epoch": ("exchange_keys", ["user_id", "broker_connection_id", "credential_version"], None),
    "ux_exchange_credentials_owner_identity": ("exchange_keys", ["user_id", "broker_connection_id", "credential_version", "id"], None),
    "ux_exchange_credentials_one_active": ("exchange_keys", ["broker_connection_id"], "(is_active IS TRUE)"),
}
TRIGGERS = {
    'broker_accounts': ('broker_account_identity_immutable', 'protect_broker_account_identity'),
    'exchange_keys': ('broker_credential_generation_immutable', 'protect_broker_credential_generation'),
    'bot_orders': ('live_order_broker_binding_immutable', 'protect_live_order_broker_binding'),
    'live_manual_order_preflights': ('live_preflight_broker_binding_immutable', 'protect_live_preflight_broker_binding'),
}


EXPECTED_FUNCTIONS = {'protect_broker_account_identity': ('a73ac1272baa3af4b17a45f8f46ca7ca21746907196d80f98d684aa4933b6c84',
                                     'plpgsql',
                                     'v',
                                     False,
                                     False,
                                     'f',
                                     None),
 'protect_broker_credential_generation': ('b4ad359b5bf0247055cc43a8ca6e56cf7ecbc4bd686e6158da376ee55d9b3e68',
                                          'plpgsql',
                                          'v',
                                          False,
                                          False,
                                          'f',
                                          None),
 'protect_live_order_broker_binding': ('2393522a6e3c556b381cae760af2b139dd13c5dcfe9e496dbd32315efb9abf1e',
                                       'plpgsql',
                                       'v',
                                       False,
                                       False,
                                       'f',
                                       None),
 'protect_live_preflight_broker_binding': ('3baaba952bb4d99d9f01915bac4d77d283a4d071cfb50c3abfaf789fccf53a44',
                                           'plpgsql',
                                           'v',
                                           False,
                                           False,
                                           'f',
                                           None)}

def schema_state(conn):
    with conn.cursor() as cur:
        found = {}
        for table in COLUMNS:
            cur.execute('SELECT attname FROM pg_attribute WHERE attrelid=to_regclass(%s) AND attnum>0 AND NOT attisdropped', (table,))
            found[table] = {r[0] for r in cur.fetchall()}
        cur.execute("SELECT pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid=to_regclass('broker_account_performance_cache') AND contype='p'")
        cache_primary_key = cur.fetchone()
        cache_identity = cache_primary_key == ('PRIMARY KEY (user_id, connection_id, connection_fingerprint)',)
        artifacts = cache_identity or bool(found['broker_accounts']) or any(found[t] & names for t, names in COLUMNS.items() if t != 'broker_accounts')
        if not artifacts:
            baseline = all(found[t] for t in COLUMNS if t != 'broker_accounts')
            return 'legacy' if baseline and cache_primary_key == ('PRIMARY KEY (user_id)',) else 'incomplete'
        if any(not names <= found[t] for t, names in COLUMNS.items()):
            return 'incomplete'
        for table, names in CONSTRAINTS.items():
            cur.execute('SELECT conname,pg_get_constraintdef(oid) FROM pg_constraint WHERE conrelid=to_regclass(%s) AND convalidated', (table,))
            definitions = dict(cur.fetchall())
            if any(definitions.get(name) != EXPECTED_CONSTRAINTS[table][name] for name in names):
                return 'incomplete'
        for table, (name, function) in TRIGGERS.items():
            cur.execute("SELECT 1 FROM pg_trigger WHERE tgrelid=to_regclass(%s) AND tgname=%s AND tgenabled IN ('O','A') AND NOT tgisinternal AND tgtype=19 AND tgqual IS NULL AND tgnargs=0 AND tgfoid=to_regprocedure(%s)", (table, name, function+'()'))
            if cur.fetchone() is None:
                return 'incomplete'
        for function, expected in EXPECTED_FUNCTIONS.items():
            cur.execute("""SELECT p.prosrc,l.lanname,p.provolatile,p.prosecdef,p.proleakproof,p.prokind,p.proconfig
                           FROM pg_proc p JOIN pg_language l ON l.oid=p.prolang
                           WHERE p.oid=to_regprocedure(%s)""", (function+'()',))
            actual = cur.fetchone()
            if actual is None or (hashlib.sha256(actual[0].encode()).hexdigest(), *actual[1:]) != expected:
                return 'incomplete'
        for name, (table, columns, predicate) in INDEXES.items():
            cur.execute("""SELECT array(SELECT a.attname FROM unnest(i.indkey) WITH ORDINALITY AS k(attnum,n)
                             JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=k.attnum
                             ORDER BY k.n), pg_get_expr(i.indpred,i.indrelid)
                           FROM pg_index i WHERE i.indexrelid=to_regclass(%s) AND i.indrelid=to_regclass(%s)
                             AND i.indisunique AND i.indisvalid AND i.indisready
                             AND i.indnkeyatts=i.indnatts AND i.indexprs IS NULL""", (name, table))
            if cur.fetchone() != (columns, predicate):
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
