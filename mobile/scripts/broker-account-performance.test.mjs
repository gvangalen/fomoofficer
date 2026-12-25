import test from 'node:test';
import assert from 'node:assert/strict';
import {canShowBrokerResult} from '../src/services/brokerAccountPerformanceModel.ts';
const base={status:'ready',coverage_complete:true,currency:'EUR',scope:'broker_spot_account',basis:'cashflow_adjusted_equity',account_binding:'a'.repeat(64),
 start_at:'2026-12-01T00:00:00Z',end_at:'2026-12-02T00:00:00Z',opening_equity_eur:1000,closing_equity_eur:1600,deposits_eur:500,withdrawals_eur:100,result_eur:200};
test('account result displays genuine gains, losses and zero in a proved dated period',()=>{
 assert.equal(canShowBrokerResult(base),true);
 assert.equal(canShowBrokerResult({...base,closing_equity_eur:1400,result_eur:0}),true);
 assert.equal(canShowBrokerResult({...base,closing_equity_eur:1300,result_eur:-100}),true);
 assert.equal(canShowBrokerResult({...base,status:'stale'}),true);
});
test('unknown, partial, missing epoch or mismatching cashflows cannot become visible profit',()=>{
 for(const delta of [{status:'syncing'},{status:'unavailable'},{coverage_complete:false},{result_eur:null},{result_eur:NaN},{deposits_eur:null},
  {withdrawals_eur:undefined},{closing_equity_eur:-1},{currency:'USD'},{scope:'bot_ledger'},{account_binding:null},{account_binding:'x'.repeat(64)},
  {end_at:base.start_at},{start_at:'invalid'},{result_eur:600},{deposits_eur:'500'},{basis:'equity_change'}])assert.equal(canShowBrokerResult({...base,...delta}),false,JSON.stringify(delta));
 assert.equal(canShowBrokerResult(null),false);assert.equal(canShowBrokerResult([]),false);
});
