import json
import os
import subprocess
from pathlib import Path
import pytest
from backend.tests.test_broker_account_identity_postgres import lab
from backend.scripts import broker_account_cutover_preflight as gate

ROOT=Path(__file__).resolve().parents[4]

@pytest.mark.parametrize('environment,status,expected', [
 ('live','sent',1),('live','sending',1),('live','pending',1),('live','ready',1),
 ('live','approved',1),('live','unknown_exchange_state',1),(None,'open',1),
 (None,None,1),('live','unrecognized',1),('paper','sent',0),('live','filled',0),
 ('live','failed',0),('live','cancelled',0),
])
def test_inventory_conservatively_blocks_every_unproved_nonpaper_order(lab,environment,status,expected):
 conn,_,_,_=lab
 with conn.cursor() as c:
  c.execute('ALTER TABLE bot_orders ADD COLUMN status TEXT')
  c.execute('INSERT INTO bot_orders(id,user_id,execution_environment,status) VALUES(701,11,%s,%s)',(environment,status))
 report=gate.cutover_impact(conn)
 assert report['unresolved_nonpaper_orders']==expected
 assert report['active_unbound_live_bots_to_pause']==0  # migration already paused unbound Live
 assert set(report)=={'schema_state','active_unbound_live_bots_to_pause','unresolved_nonpaper_orders','active_credential_count'}


def test_missing_order_status_is_unknown_not_zero(lab):
 conn,_,_,_=lab
 with pytest.raises(Exception):gate.cutover_impact(conn)


@pytest.mark.parametrize('pilot,orders,allowed',[('',0,True),('',1,False),(' ',0,False),('not-a-grant',0,False),('1:9',0,False)])
def test_cli_never_logs_or_changes_protected_pilot(monkeypatch,capsys,pilot,orders,allowed):
 calls=[]
 class Conn:
  def set_session(self,**kw):calls.append(kw)
  def close(self):calls.append('closed')
 monkeypatch.setenv('FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT',pilot)
 monkeypatch.setattr(gate,'get_db_connection',lambda:Conn())
 monkeypatch.setattr(gate,'cutover_impact',lambda c:{'schema_state':'legacy','active_unbound_live_bots_to_pause':2,'unresolved_nonpaper_orders':orders,'active_credential_count':1})
 if allowed:gate.main()
 else:
  with pytest.raises(SystemExit):gate.main()
 out=capsys.readouterr();data=json.loads(out.out)
 assert data['ready']==allowed and data['exact_live_pilot_disabled']==(pilot=='')
 assert os.environ['FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT']==pilot
 assert '1:9' not in out.out+out.err and 'not-a-grant' not in out.out+out.err
 assert calls==[{'readonly':True},'closed']


def test_ops_inventory_runs_after_quiescence_before_identity_migration():
 s=(ROOT/'ops/deploy/deploy_env.sh').read_text()
 assert s.index('requires the exact Live pilot to be disabled')<s.index("advance_deploy_step 'broker_identity_writer_quiesce'")
 assert s.index("advance_deploy_step 'broker_identity_writer_quiesce'")<s.index('python3 -m backend.scripts.broker_account_cutover_preflight')<s.index('run_migration backend/scripts/migrations/2026_12_26_broker_account_identity.py')


@pytest.mark.parametrize('value',['1:9',' ',None])
def test_effective_pm2_pilot_cannot_survive_no_order_release(tmp_path,value):
 fake=tmp_path/'pm2';fake.write_text('#!/bin/sh\ncat "$FAKE_PM2_PAYLOAD"\n');fake.chmod(0o700)
 payload=tmp_path/'pm2.json';sha='a'*40
 env={**os.environ,'APP_ENV':'production','TRADAMIND_WORKER_TOPOLOGY':'compact','TRADAMIND_BUILD_COMMIT_SHA':sha,'PM2_BIN':str(fake),'FAKE_PM2_PAYLOAD':str(payload)}
 env.pop('FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT',None)
 script="const apps=require(process.argv[1]).createEcosystem('production').apps;process.stdout.write(JSON.stringify(apps.map(app=>({name:app.name,pid:101,pm2_env:{status:'online',env:{...app.env,TRADAMIND_BUILD_COMMIT_SHA:process.argv[2]}}}))));"
 apps=json.loads(subprocess.run(['node','-e',script,str(ROOT/'ops/deploy/ecosystem.shared.js'),sha],env=env,check=True,capture_output=True,text=True).stdout)
 payload.write_text(json.dumps(apps));checker=ROOT/'ops/deploy/check_finn_runtime_policy.js'
 assert subprocess.run(['node',str(checker)],env=env,capture_output=True).returncode==0
 target=next(a for a in apps if a['name']=='backend');target['pm2_env']['env']['FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT']=value
 payload.write_text(json.dumps(apps));r=subprocess.run(['node',str(checker)],env=env,capture_output=True,text=True)
 assert r.returncode==1 and json.loads(r.stdout)['broker_execution_disabled'] is False
 assert '1:9' not in r.stdout


@pytest.mark.parametrize('nested,outer,allowed', [('', 'absent', True), ('1:9', 'absent', False), (' ', 'absent', False), (None, 'absent', False), ('missing', 'absent', False), ('', '1:9', False), ('', None, False), ('', '', True)])
@pytest.mark.parametrize('name', ['backend', 'custom-api', 'worker-alias'])
def test_old_effective_pm2_grants_are_verified_before_stop(tmp_path,nested,outer,allowed,name):
 s=(ROOT/'ops/deploy/deploy_env.sh').read_text();code=s.split("<<'PYBROKER_PILOT'\n",1)[1].split('\nPYBROKER_PILOT',1)[0]
 metadata={'env':{}}
 if nested!='missing':metadata['env']['FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT']=nested
 if outer!='absent':metadata['FOMO_EXACT_LIVE_MANUAL_ORDER_PILOT']=outer
 inventory=tmp_path/'private.json';inventory.write_text(json.dumps([{'name':name,'pm2_env':metadata}]))
 import sys
 r=subprocess.run([sys.executable,'-c',code],env={**os.environ,'PM2_INVENTORY_FILE':str(inventory),'BROKER_WRITER_APPS':'backend,custom-api,worker-alias,celery-worker-default'},capture_output=True,text=True)
 assert (r.returncode==0) is allowed
 assert '1:9' not in r.stdout+r.stderr
 assert s.index("<<'PYBROKER_PILOT'")<s.index('pm2 stop',s.index("advance_deploy_step 'broker_identity_writer_quiesce'"))<s.index("git reset --hard '$TARGET_COMMIT_FULL'")
