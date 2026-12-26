"""Exercise deployment gates offline; never execute PM2, SSH or deployment."""
import json
import os
import subprocess
import sys
from pathlib import Path
import pytest
from backend.tests.test_broker_account_identity_postgres import lab
from backend.scripts.broker_account_migration_state import schema_state

ROOT = Path(__file__).resolve().parents[4]
DEPLOY = ROOT/'ops/deploy/deploy_env.sh'
ROLLBACK = ROOT/'ops/deploy/rollback_env.sh'


def test_cutover_quiesces_before_checkout_and_schema_startup():
    s=DEPLOY.read_text()
    assert s.index("advance_deploy_step 'broker_identity_writer_quiesce'") < s.index("git reset --hard '$TARGET_COMMIT_FULL'")
    assert s.index('private_pm2_inventory',s.index("advance_deploy_step 'broker_identity_writer_quiesce'")) < s.index("git reset --hard '$TARGET_COMMIT_FULL'")
    assert s.index('2026_12_25_broker_account_performance.py') < s.index('2026_12_26_broker_account_identity.py') < s.index("advance_deploy_step 'schema_health'")
    assert 'backend_only is disabled' in s[:s.index('Committing & pushing')]


@pytest.mark.parametrize('status,pid,allowed', [('stopped',0,True),('errored',0,True),('online',12,False),('launching',0,False),('waiting restart',0,False),('stopped',12,False)])
def test_precheckout_inventory_refuses_live_or_restarting_writers(tmp_path,status,pid,allowed):
    s=DEPLOY.read_text();code=s.split("<<'PYBROKER'\n",1)[1].split('\nPYBROKER',1)[0]
    inventory=tmp_path/'private.json';inventory.write_text(json.dumps([{'name':'backend','pid':pid,'pm2_env':{'status':status}}]))
    result=subprocess.run([sys.executable,'-c',code],env={**os.environ,'PM2_INVENTORY_FILE':str(inventory),'BROKER_WRITER_APPS':'backend,worker'},capture_output=True)
    assert (result.returncode==0) is allowed


@pytest.mark.parametrize('state,supported,allowed',[('legacy',False,True),('current',True,True),('current',False,False),('incomplete',True,False),('unknown',True,False),('query_failure',True,False),('missing_probe',True,False)])
def test_rollback_uses_actual_schema_and_target_capability_before_checkout(tmp_path,state,supported,allowed):
    script=ROLLBACK.read_text().split('# Never revive singleton writers after broker identity has been persisted.\n',1)[1].split('echo "↩️ Rolling',1)[0]
    backend=tmp_path/'backend/fomoofficer-backend/backend/scripts';backend.mkdir(parents=True)
    if state!='missing_probe':(backend/'broker_account_migration_state.py').touch()
    tools=tmp_path/'tools';tools.mkdir()
    for name,body in {'python3':('exit 7' if state=='query_failure' else f'printf "%s\\n" {state}'), 'git':("printf '%s\\n' 'BROKER_ACCOUNT_SCHEMA_CONTRACT = 1'" if supported else 'exit 1')}.items():
        p=tools/name;p.write_text('#!/bin/sh\n'+body+'\n');p.chmod(0o700)
    result=subprocess.run(['/bin/bash','-euo','pipefail','-c',script],cwd=tmp_path,env={**os.environ,'PATH':str(tools)+':/usr/bin:/bin','ROLLBACK_COMMIT':'test','TARGET_BACKEND_DIR':'backend/fomoofficer-backend'},capture_output=True)
    assert (result.returncode==0) is allowed


def test_schema_probe_refuses_partial_or_disabled_contract(lab):
    conn,_,_,_=lab
    assert schema_state(conn)=='current'
    with conn.cursor() as c:c.execute('ALTER TABLE bot_orders DISABLE TRIGGER live_order_broker_binding_immutable')
    assert schema_state(conn)=='incomplete'
    with conn.cursor() as c:c.execute('ALTER TABLE bot_orders ENABLE TRIGGER live_order_broker_binding_immutable')
    assert schema_state(conn)=='current'
    with conn.cursor() as c:c.execute('DROP INDEX ux_broker_accounts_active_provider_region')
    assert schema_state(conn)=='incomplete'


@pytest.mark.parametrize('mutate', [
    "CREATE OR REPLACE FUNCTION protect_broker_credential_generation() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END $$",
    "ALTER FUNCTION protect_broker_account_identity() SECURITY DEFINER",
    "ALTER TABLE bot_configs DROP CONSTRAINT fk_bot_broker_epoch; ALTER TABLE bot_configs ADD CONSTRAINT fk_bot_broker_epoch CHECK(TRUE)",
    "ALTER TABLE bot_orders DROP CONSTRAINT ck_order_broker_binding; ALTER TABLE bot_orders ADD CONSTRAINT ck_order_broker_binding CHECK(TRUE)",
    "DROP INDEX ux_broker_accounts_active_provider_region; CREATE UNIQUE INDEX ux_broker_accounts_active_provider_region ON broker_accounts(id)",
    "CREATE FUNCTION wrong_broker_trigger() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RETURN NEW; END $$; DROP TRIGGER broker_account_identity_immutable ON broker_accounts; CREATE TRIGGER broker_account_identity_immutable BEFORE UPDATE ON broker_accounts FOR EACH ROW EXECUTE FUNCTION wrong_broker_trigger()",
])
def test_schema_probe_refuses_same_name_wrong_contract(lab,mutate):
    conn,_,_,_=lab
    assert schema_state(conn)=='current'
    with conn.cursor() as c:c.execute(mutate)
    assert schema_state(conn)=='incomplete'


def test_schema_probe_requires_proven_legacy_and_detects_partial_columns(lab):
    conn,schema,_,_=lab
    isolated=schema+'_legacy'
    with conn.cursor() as c:
        c.execute(f'CREATE SCHEMA {isolated}; SET search_path TO {isolated}')
    try:
        assert schema_state(conn)=='incomplete'  # an empty/unknown database is not legacy
        with conn.cursor() as c:
            for table in ('exchange_keys','bot_configs','bot_orders','live_manual_order_preflights','live_portfolio_cash_allocations'):
                c.execute(f'CREATE TABLE {table}(user_id INTEGER)')
            c.execute('CREATE TABLE broker_account_performance_cache(user_id INTEGER PRIMARY KEY)')
        assert schema_state(conn)=='legacy'
        with conn.cursor() as c:c.execute('ALTER TABLE bot_configs ADD COLUMN broker_connection_id BIGINT')
        assert schema_state(conn)=='incomplete'
    finally:
        with conn.cursor() as c:c.execute(f'SET search_path TO {schema}; DROP SCHEMA {isolated} CASCADE')
