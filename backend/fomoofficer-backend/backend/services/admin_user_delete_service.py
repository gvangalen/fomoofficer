"""Bounded, owner-checked deletion of disposable inactive chat/Paper accounts.

This is not a general customer-data erasure service. Unknown ownership shapes
fail closed; no constraints are altered and no unrelated owner is modified.
"""
from datetime import datetime, timezone
import os
import re
import time

from fastapi import HTTPException
from sqlalchemy import select, text
from sqlalchemy.exc import DBAPIError

from backend.infrastructure.models import User, SystemLog

TEST_ADDRESS = re.compile(r"@(?:[^@]+\.)?(?:example|invalid|test)$", re.IGNORECASE)
MAX_TABLES, MAX_EDGES, MAX_ROWS = 180, 400, 5000
# Legacy Paper tables use NO ACTION owner FKs. This order matches their
# dependency direction; all inbound references are checked before any delete.
PAPER_CLEANUP = (
    'bot_trade_plans', 'bot_executions', 'bot_ledger', 'bot_orders',
    'bot_decisions', 'bot_portfolio_snapshots', 'portfolio_balance_snapshots',
    'bot_portfolios', 'bot_configs', 'strategies', 'regime_memory',
)
OWNERLESS_LEAVES = {
    ('chat_messages', 'chat_sessions', 'session_id', 'id'),
    ('finn_v2_run_dispatches', 'finn_v2_runs', 'run_id', 'id'),
}
PROTECTED_MARKERS = {'finn_production_qa_v1', 'finn_production_build_v1'}
PROTECTED_EMAILS = {'finn-protected-build@tradamind.example', 'finn-protected-qa@tradamind.example'}


def fail(code='ACCOUNT_DEPENDENCIES'):
    raise HTTPException(status_code=409, detail={'code': code})


def quoted(name):
    return '"' + name.replace('"', '""') + '"'


def check_target(target, actor_id, confirm_email):
    if target is None:
        raise HTTPException(status_code=404, detail={'code': 'ACCOUNT_NOT_FOUND'})
    prefs = target.ai_preferences if isinstance(target.ai_preferences, dict) else {}
    if target.id == actor_id or target.role != 'user' or is_protected_account(target):
        fail('ACCOUNT_PROTECTED')
    if confirm_email.strip().casefold() != target.email.casefold():
        raise HTTPException(status_code=422, detail={'code': 'EMAIL_CONFIRMATION_MISMATCH'})
    if target.is_active is not False:
        fail('ACCOUNT_MUST_BE_BLOCKED')
    if not TEST_ADDRESS.search(target.email):
        fail('ACCOUNT_NOT_TEST_ADDRESS')
    lease = prefs.get('finn_temp_qa')
    if isinstance(lease, dict) and lease.get('status') == 'active':
        try:
            until = datetime.fromisoformat(lease['expires_at'].replace('Z', '+00:00'))
            if until.tzinfo is None or until > datetime.now(timezone.utc):
                fail('ACCOUNT_HAS_ACTIVE_WORK')
        except (KeyError, TypeError, ValueError):
            fail('ACCOUNT_HAS_ACTIVE_WORK')


def is_protected_account(target):
    prefs = target.ai_preferences if isinstance(target.ai_preferences, dict) else {}
    ids = set()
    for key in ('FINN_QA_USER_ID', 'FINN_BUILD_SMOKE_USER_ID'):
        try:
            ids.add(int(os.getenv(key, '')))
        except ValueError:
            pass
    return (target.id in ids or prefs.get('qa_fixture') in PROTECTED_MARKERS
            or target.email.lower() in PROTECTED_EMAILS)


class AdminUserDeleteService:
    def __init__(self, db):
        self.db = db
        self.params = {}
        self.deadline = 0

    async def execute(self, *args, **kwargs):
        if time.monotonic() > self.deadline:
            fail('ACCOUNT_TOO_LARGE')
        result = await self.db.execute(*args, **kwargs)
        if time.monotonic() > self.deadline:
            fail('ACCOUNT_TOO_LARGE')
        return result

    async def exists(self, sql):
        return bool((await self.execute(text('SELECT EXISTS (' + sql + ')'), self.params)).scalar())

    async def delete(self, user_id, *, actor_id, confirm_email):
        self.params = {'uid': user_id}
        self.deadline = time.monotonic() + 20
        try:
            await self.execute(text("SET LOCAL lock_timeout='1500ms'"))
            await self.execute(text("SET LOCAL statement_timeout='5000ms'"))
            target = (await self.execute(select(User).where(User.id == user_id).with_for_update())).scalars().first()
            check_target(target, actor_id, confirm_email)
            tables, edges = await self._catalog()
            owned = {name for name, row in tables.items() if row['owner_type'] in ('int4', 'int8')}
            if (any(row['owner_type'] not in (None, 'int4', 'int8') for row in tables.values())
                    or any(tables[name]['rls'] or tables[name]['kind'] != 'r' for name in owned)):
                fail()
            # Lock every owned parent before checking inbound rows. The parent
            # FK locks then serialize even a different owner's late reference.
            counts = {'users': 1}
            budget = 1
            for name in sorted(owned):
                rows = (await self.execute(text(
                    f'SELECT 1 FROM public.{quoted(name)} WHERE user_id=:uid LIMIT {MAX_ROWS + 1} FOR UPDATE'
                ), self.params)).all()
                counts[name] = len(rows)
                budget += len(rows)
                if budget > MAX_ROWS:
                    fail('ACCOUNT_TOO_LARGE')
            self.rows_seen = budget
            populated = {name for name, count in counts.items() if count}
            if any(tables[name]['rls'] or tables[name]['kind'] != 'r' for name in populated):
                fail()
            await self._eligibility(tables, counts)
            affected = {'users'} | {name for name in PAPER_CLEANUP if counts.get(name)}
            while True:
                additions = {e['child'] for e in edges if e['parent'] in affected and e['action'] in ('c', 'n', 'd')}
                if additions.issubset(affected):
                    break
                affected.update(additions)
            if any(e['child_schema'] != 'public' or e['action'] == 'd' for e in edges if e['parent'] in affected):
                fail()
            await self._triggers(affected)
            await self._triggers({'system_logs'}, insert=True)
            await self._inbound(tables, edges, counts, owned)
            await self._coverage(edges, counts, owned)
            # Cost accounting survives, without the removed test identity.
            if counts.get('ai_usage_logs'):
                if 'user_email_snapshot' not in tables['ai_usage_logs']['columns']:
                    fail()
                await self.execute(text('UPDATE ai_usage_logs SET user_email_snapshot=NULL WHERE user_id=:uid'), self.params)
            for name in PAPER_CLEANUP:
                if counts.get(name):
                    await self.execute(text(f'DELETE FROM public.{quoted(name)} WHERE user_id=:uid'), self.params)
            self.db.add(SystemLog(level='info', source='admin', user_id=actor_id,
                                  message='Admin permanently deleted test account',
                                  metadata_json={'target_user_id': user_id, 'action': 'delete_test_account'}))
            deleted = await self.execute(text('DELETE FROM users WHERE id=:uid AND is_active=FALSE RETURNING id'), self.params)
            if deleted.scalar() != user_id:
                fail()
            await self.db.commit()
            return {'id': user_id, 'deleted': True}
        except HTTPException:
            await self.db.rollback()
            raise
        except DBAPIError:
            await self.db.rollback()
            fail()
        except Exception:
            await self.db.rollback()
            raise

    async def _catalog(self):
        rows = (await self.execute(text("""
            SELECT c.relname AS name, c.relkind::text AS kind, c.relrowsecurity AS rls,
                array_agg(a.attname) AS columns,
                MAX(CASE WHEN a.attname='user_id' THEN t.typname END) AS owner_type
            FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum>0 AND NOT a.attisdropped
            JOIN pg_type t ON t.oid=a.atttypid
            WHERE n.nspname='public' AND c.relkind IN ('r','p')
            GROUP BY c.oid,c.relname,c.relkind,c.relrowsecurity
        """))).mappings().all()
        fks = (await self.execute(text("""
            SELECT cn.nspname AS child_schema, ch.relname AS child,
                   pn.nspname AS parent_schema, p.relname AS parent,
                   c.confdeltype::text AS action,
                   ARRAY(SELECT a.attname FROM unnest(c.conkey) WITH ORDINALITY k(num,ord)
                         JOIN pg_attribute a ON a.attrelid=ch.oid AND a.attnum=k.num ORDER BY k.ord) AS child_cols,
                   ARRAY(SELECT a.attname FROM unnest(c.confkey) WITH ORDINALITY k(num,ord)
                         JOIN pg_attribute a ON a.attrelid=p.oid AND a.attnum=k.num ORDER BY k.ord) AS parent_cols
            FROM pg_constraint c JOIN pg_class ch ON ch.oid=c.conrelid
            JOIN pg_namespace cn ON cn.oid=ch.relnamespace
            JOIN pg_class p ON p.oid=c.confrelid JOIN pg_namespace pn ON pn.oid=p.relnamespace
            WHERE c.contype='f' AND (pn.nspname='public' OR cn.nspname='public')
        """))).mappings().all()
        if not rows or len(rows) > MAX_TABLES or not fks or len(fks) > MAX_EDGES:
            fail()
        return {row['name']: row for row in rows}, list(fks)

    async def _eligibility(self, tables, counts):
        if counts.get('exchange_keys'):
            fail('ACCOUNT_HAS_LIVE_DATA')
        for name, count in counts.items():
            if not count or name == 'users':
                continue
            if name.startswith(('live_', 'finn_live_', 'finn_exchange_', 'finn_bybit_', 'bot_order_recovery_')):
                fail('ACCOUNT_HAS_LIVE_DATA')
            cols = tables[name]['columns']
            where = f'FROM public.{quoted(name)} WHERE user_id=:uid'
            if 'execution_environment' in cols and await self.exists(f"SELECT 1 {where} AND execution_environment IS DISTINCT FROM 'paper'"):
                fail('ACCOUNT_HAS_LIVE_DATA')
            if name == 'bot_configs' and await self.exists(f"SELECT 1 {where} AND (is_live IS DISTINCT FROM FALSE OR is_active IS DISTINCT FROM FALSE OR mode='live')"):
                fail('ACCOUNT_HAS_ACTIVE_WORK')
            if name in ('bot_orders', 'bot_decisions'):
                terminal = "('filled','cancelled','rejected','error','failed')" if name == 'bot_orders' else "('executed','skipped','failed','failed_execution')"
                if await self.exists(f'SELECT 1 {where} AND (status IS NULL OR status NOT IN {terminal})'):
                    fail('ACCOUNT_HAS_ACTIVE_WORK')
            if name in ('finn_v2_runs', 'finn_v2_executions') and await self.exists(f'SELECT 1 {where} AND completed_at IS NULL'):
                fail('ACCOUNT_HAS_ACTIVE_WORK')
        if counts.get('finn_v2_runs') and 'finn_v2_run_dispatches' in tables:
            if await self.exists("SELECT 1 FROM finn_v2_run_dispatches d JOIN finn_v2_runs r ON r.id=d.run_id WHERE r.user_id=:uid AND (d.status IS NULL OR d.status NOT IN ('completed','terminal_failure') OR d.completed_at IS NULL OR d.lease_expires_at IS NOT NULL)"):
                fail('ACCOUNT_HAS_ACTIVE_WORK')

    async def _triggers(self, populated, changed_columns=(), insert=False):
        rules = (await self.execute(text("""
            SELECT c.relname AS name FROM pg_rewrite r
            JOIN pg_class c ON c.oid=r.ev_class JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND r.rulename!='_RETURN'
        """))).mappings().all()
        if any(row['name'] in populated for row in rules):
            fail()
        rows = (await self.execute(text("""
            SELECT c.relname AS name, t.tgtype AS events,
                ARRAY(SELECT a.attname FROM unnest(t.tgattr::smallint[]) k(num)
                      JOIN pg_attribute a ON a.attrelid=c.oid AND a.attnum=k.num) AS update_columns
            FROM pg_trigger t JOIN pg_class c ON c.oid=t.tgrelid
            JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND NOT t.tgisinternal AND t.tgenabled!='D'
        """))).mappings().all()
        for row in rows:
            if row['name'] not in populated:
                continue
            if row['events'] & 8 or (insert and row['events'] & 4):
                fail()
            changes = set(changed_columns)
            if row['name'] == 'ai_usage_logs':
                changes.update(('user_id', 'user_email_snapshot'))
            if changes and row['events'] & 16 and (not row['update_columns'] or changes.intersection(row['update_columns'])):
                fail()

    async def _inbound(self, tables, edges, counts, owned):
        leaves = set()
        for edge in edges:
            parent, child = edge['parent'], edge['child']
            if not counts.get(parent):
                continue
            if (edge['parent_schema'] != 'public' or edge['child_schema'] != 'public'
                    or child not in tables or tables[child]['rls'] or tables[child]['kind'] != 'r'
                    or not edge['child_cols'] or len(edge['child_cols']) != len(edge['parent_cols'])):
                fail()
            pairs = list(zip(edge['child_cols'], edge['parent_cols']))
            cc, pc = pairs[0]
            owner = 'id' if parent == 'users' else 'user_id'
            on = ' AND '.join(f'c.{quoted(c)}=p.{quoted(p)}' for c, p in pairs)
            join = f'FROM public.{quoted(child)} c JOIN public.{quoted(parent)} p ON {on} WHERE p.{owner}=:uid'
            if edge['action'] in ('n', 'd'):
                await self._triggers({child}, changed_columns=edge['child_cols'])
            selected = 'c.user_id' if child in owned else '1'
            matched = (await self.execute(text(f'SELECT {selected} {join} LIMIT {MAX_ROWS + 1} FOR UPDATE OF c'), self.params)).all()
            if len(matched) > MAX_ROWS:
                fail('ACCOUNT_TOO_LARGE')
            if not matched:
                continue
            if parent == 'ai_usage_logs' or edge['action'] == 'd':
                fail()
            if len(pairs) > 1 and (child not in owned or ('user_id', 'user_id') not in pairs):
                fail()
            if child in owned:
                if any(row[0] != self.params['uid'] for row in matched):
                    fail('ACCOUNT_CROSS_OWNER_REFERENCE')
            else:
                identity = (child, parent, cc, pc)
                if (identity not in OWNERLESS_LEAVES or edge['action'] != 'c'
                        or len([fk for fk in edges if fk['child'] == child]) != 1
                        or any(fk['parent'] == child for fk in edges)):
                    fail()
                if child not in leaves:
                    self.rows_seen += len(matched)
                    if self.rows_seen > MAX_ROWS:
                        fail('ACCOUNT_TOO_LARGE')
                leaves.add(child)
        if leaves:
            await self._triggers(leaves)

    async def _coverage(self, edges, counts, owned):
        # Every target owner row must be deleted by a verified cascade path,
        # the small Paper policy, or the explicit cost-accounting exception.
        covered = {'users'}
        remaining = {name for name in owned if counts.get(name)}
        while remaining:
            progress = set()
            for name in remaining:
                direct = [e for e in edges if e['child'] == name and e['parent'] == 'users'
                          and e['child_schema'] == e['parent_schema'] == 'public'
                          and e['child_cols'] == ['user_id'] and e['parent_cols'] == ['id']]
                if name != 'ai_usage_logs' and any(e['action'] not in ('a', 'r', 'c') for e in direct):
                    fail()
                if name == 'ai_usage_logs':
                    all_outgoing = [e for e in edges if e['child'] == name]
                    if len(direct) != 1 or len(all_outgoing) != 1 or direct[0]['action'] != 'n':
                        fail()
                    progress.add(name)
                elif direct and all(e['action'] == 'c' for e in direct):
                    progress.add(name)
                elif name in PAPER_CLEANUP and direct and all(e['action'] in ('a','r','c') for e in direct):
                    progress.add(name)
                else:
                    paths = [e for e in edges if e['child'] == name and e['parent'] in covered
                             and e['action'] == 'c' and len(e['child_cols']) == len(e['parent_cols']) == 1
                             and e['child_schema'] == e['parent_schema'] == 'public']
                    conditions = []
                    for edge in paths:
                        parent = edge['parent']
                        owner = 'id' if parent == 'users' else 'user_id'
                        conditions.append(f'EXISTS (SELECT 1 FROM public.{quoted(parent)} p WHERE p.{quoted(edge["parent_cols"][0])}=c.{quoted(edge["child_cols"][0])} AND p.{owner}=:uid)')
                    if conditions and not await self.exists(f'SELECT 1 FROM public.{quoted(name)} c WHERE c.user_id=:uid AND NOT (' + ' OR '.join(conditions) + ')'):
                        progress.add(name)
            if not progress:
                fail()
            covered.update(progress - {'ai_usage_logs'})
            remaining -= progress
