"""Read-only aggregate inventory for the no-order broker UI/binding release."""
import json
import os
from backend.utils.db import get_db_connection
from backend.scripts.broker_account_migration_state import schema_state

# Unknown statuses/environments are never assumed settled or Paper.
TERMINAL_ORDER_STATES = ('filled', 'failed', 'canceled', 'cancelled', 'rejected', 'expired', 'settled')


def cutover_impact(conn):
    state = schema_state(conn)
    if state not in ('legacy', 'current'):
        raise ValueError('broker_cutover_schema_unknown')
    with conn.cursor() as cur:
        cur.execute("SELECT attname FROM pg_attribute WHERE attrelid=to_regclass('bot_configs') AND attnum>0 AND NOT attisdropped")
        fields = {r[0] for r in cur.fetchall()}
        if not {'id', 'user_id', 'is_live', 'is_active'} <= fields:
            raise ValueError('broker_cutover_schema_unknown')
        unbound = '(broker_connection_id IS NULL OR broker_credential_version IS NULL)' if state == 'current' else 'TRUE'
        cur.execute('SELECT COUNT(*) FROM bot_configs WHERE is_live IS TRUE AND is_active IS TRUE AND '+unbound)
        active_unbound = cur.fetchone()[0]
        # All unresolved non-Paper orders block this restricted cutover,
        # including a fully bound order. No recovery compatibility is guessed.
        cur.execute("""SELECT COUNT(*) FROM bot_orders
                       WHERE execution_environment IS DISTINCT FROM 'paper'
                         AND (status IS NULL OR status <> ALL(%s))""", (list(TERMINAL_ORDER_STATES),))
        unresolved = cur.fetchone()[0]
        cur.execute('SELECT COUNT(*) FROM exchange_keys WHERE is_active IS TRUE')
        credentials = cur.fetchone()[0]
    return {'schema_state': state, 'active_unbound_live_bots_to_pause': active_unbound,
            'unresolved_nonpaper_orders': unresolved, 'active_credential_count': credentials}


def main():
    # Exact empty only; never strip a malformed/nonempty protected grant.
    pilot_empty = os.environ.get('FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT', '') == ''
    conn = get_db_connection()
    if conn is None:
        raise SystemExit('broker_cutover_inventory_unavailable')
    try:
        conn.set_session(readonly=True)
        try:
            impact = cutover_impact(conn)
        except Exception:
            raise SystemExit('broker_cutover_inventory_unavailable') from None
    finally:
        conn.close()
    ready = pilot_empty and impact['unresolved_nonpaper_orders'] == 0
    print(json.dumps({**impact, 'exact_live_pilot_disabled': pilot_empty, 'ready': ready}, sort_keys=True))
    if not ready:
        raise SystemExit('broker_cutover_requires_no_order_policy_and_drained_orders')


if __name__ == '__main__':
    main()
