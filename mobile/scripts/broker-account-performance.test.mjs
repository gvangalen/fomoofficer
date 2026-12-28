import test from 'node:test';
import assert from 'node:assert/strict';
import {canShowBrokerResult,readBrokerAccountResult} from '../src/services/brokerAccountPerformanceModel.ts';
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

async function verifyImmediateRead(reader) {
 const cached={...base,status:'stale',sync_required:true};
 let finish, published, posts=0;
 const waiting=reader(async(path)=>{
  if(path.endsWith('/sync')){posts++;return new Promise(resolve=>{finish=resolve;});}
  return cached;
 },()=>true,new AbortController().signal,value=>{published=value;});
 await new Promise(setImmediate);
 assert.equal(published,cached);assert.equal(posts,1);
 finish({...base,result_eur:0,closing_equity_eur:1400});
 assert.equal((await waiting).result_eur,0);
}
test('cached authenticated result is published while the slow sync is still pending',()=>verifyImmediateRead(readBrokerAccountResult));
test('refresh failure keeps only a validated cached result',async()=>{
 for(const cached of [{...base,status:'stale',sync_required:true},{sync_required:true}]){
  const call=readBrokerAccountResult(async path=>{if(path.endsWith('/sync'))throw new TypeError('offline');return cached;},()=>true,new AbortController().signal);
  if(canShowBrokerResult(cached))assert.equal(await call,cached);else await assert.rejects(call,/offline/);
 }
});
test('retired selection cannot publish the completed refresh',async()=>{
 let active=true,finish;const published=[];
 const waiting=readBrokerAccountResult(async path=>path.endsWith('/sync')?new Promise(resolve=>{finish=resolve;}):({...base,sync_required:true}),()=>active,new AbortController().signal,value=>published.push(value));
 await new Promise(setImmediate);active=false;finish(base);
 assert.equal(await waiting,null);assert.equal(published.length,1);
});
test('an authoritative unavailable refresh replaces the previous cached value',async()=>{
 const unavailable={status:'unavailable',reason:'account_changed'};
 const data=await readBrokerAccountResult(async path=>path.endsWith('/sync')?unavailable:({...base,sync_required:true}),()=>true,new AbortController().signal);
 assert.equal(data,unavailable);assert.equal(canShowBrokerResult(data),false);
});

test('retirement during cached publication prevents the optional POST',async()=>{
 let active=true;const calls=[];
 const result=await readBrokerAccountResult(async path=>{calls.push(path);return {...base,sync_required:true};},()=>active,new AbortController().signal,()=>{active=false;});
 assert.equal(result,null);assert.equal(calls.length,1);
});

test('only a clean pending refresh for the same account retains the verified dated result',async()=>{
 const cached={...base,status:'stale',sync_required:true};
 const pending={status:'syncing',reason:null,sync_required:true,account_binding:base.account_binding,currency:base.currency,scope:base.scope,basis:base.basis};
 for(const delta of [{},{account_binding:'b'.repeat(64)},{reason:'history_invalid'},{currency:'USD'},{scope:'bot_ledger'},{status:'unavailable'}]){
  const refreshed={...pending,...delta};
  const result=await readBrokerAccountResult(async path=>path.endsWith('/sync')?refreshed:cached,()=>true,new AbortController().signal);
  assert.equal(result,Object.keys(delta).length?refreshed:cached);
 }
});

test('explicit HTTP denial or server failure cannot retain a cached result',async()=>{
 for(const status of [400,401,403,409,429,500]){
  const denied=Object.assign(new Error('request denied'),{status});
  await assert.rejects(readBrokerAccountResult(async path=>{if(path.endsWith('/sync'))throw denied;return {...base,sync_required:true};},()=>true,new AbortController().signal),error=>error===denied);
 }
});
test('native transport status zero and timeout can retain a validated result',async()=>{
 for(const failure of [Object.assign(new Error('network'),{status:0}),Object.assign(new Error('timeout'),{name:'TimeoutError'})]){
  const cached={...base,status:'stale',sync_required:true};
  assert.equal(await readBrokerAccountResult(async path=>{if(path.endsWith('/sync'))throw failure;return cached;},()=>true,new AbortController().signal),cached);
 }
});
