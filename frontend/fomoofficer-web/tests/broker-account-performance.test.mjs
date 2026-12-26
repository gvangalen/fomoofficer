import test from 'node:test';
import assert from 'node:assert/strict';
import {canShowBrokerResult} from '../lib/brokerAccountPerformance.mjs';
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

// Exercise the real component poll with the repository's real parsed-JSON
// fetchAuth function. The network alone is a deterministic provider double.
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';
import React from 'react';
import ts from 'typescript';
import {readBrokerAccountResult} from '../lib/brokerAccountPerformance.mjs';
const authSource=readFileSync(new URL('../lib/api/auth.ts',import.meta.url),'utf8');
const authFn=authSource.slice(authSource.indexOf('async function fetchAuthInternal('),authSource.indexOf('export const fetchAuth ='));
const component=ts.transpileModule(readFileSync(new URL('../components/portfolio/BrokerAccountResult.jsx',import.meta.url),'utf8'),{compilerOptions:{jsx:ts.JsxEmit.React,module:ts.ModuleKind.CommonJS,esModuleInterop:true}}).outputText;
const formatExports={};
runInNewContext(ts.transpileModule(readFileSync(new URL('../lib/i18n.ts',import.meta.url),'utf8'),{compilerOptions:{module:ts.ModuleKind.CommonJS}}).outputText,{exports:formatExports,Intl,Date});
const copies=JSON.parse(readFileSync(new URL('../lib/brokerAccountPerformanceCopy.json',import.meta.url),'utf8'));
function mount({holdGet=false,holdSync=false,getResult={sync_required:true},result=base}={}){
 const calls=[],state=[],effects=[];let cursor=0,tree,releaseGet,releaseSync,cleanup;
 const context={AbortController,Headers,Promise,Error,JSON,Object,String,
  IS_NATIVE_APP:false,API_BASE_URL:'https://local-fixture.invalid',
  suppressDiagnosticConsentRawLog:()=>false,console:{warn(){},log(){},error(){}},
  getCsrfToken:()=> 'local-csrf',ensureCsrfCookie:async()=>true,buildAuthHeaders:()=>new Headers({'X-CSRF-Token':'local-csrf'}),
  apiRefresh:async()=>({success:false}),
  fetch:async(url,options)=>{
   calls.push({url,options});
   if(holdGet&&options.method!=='POST')await new Promise(resolve=>{releaseGet=resolve;});
   if(holdSync&&options.method==='POST')await new Promise(resolve=>{releaseSync=resolve;});
   return {ok:true,status:200,headers:new Headers({'content-type':'application/json'}),
    json:async()=>options.method==='POST'?result:getResult};
  }};
 runInNewContext(ts.transpileModule(authFn,{compilerOptions:{target:ts.ScriptTarget.ES2022}}).outputText+'\nglobalThis.fetchAuth=fetchAuthInternal;',context);
 const hooks={
  useRef:()=>{const i=cursor++;return state[i]||=( {current:null});},
  useState:initial=>{const i=cursor++;if(!(i in state))state[i]=initial;return [state[i],value=>{state[i]=value;}];},
  useEffect:fn=>effects.push(fn),
 };
 const exports={};
 runInNewContext(component,{React,exports,document:{visibilityState:'visible'},AbortController,
  setTimeout:()=>1,clearTimeout(){},Date,
  require:id=>id==='react'?hooks:id==='lucide-react'?{Info:()=>null}:id==='@/lib/api/auth'?{fetchAuth:context.fetchAuth}:
   id==='@/lib/i18n'?formatExports:id==='@/lib/brokerAccountPerformance.mjs'?{canShowBrokerResult,readBrokerAccountResult}:copies});
 const props={ownerId:1,locale:'nl',connectionId:7,credentialVersion:1};
 const render=(next={})=>{Object.assign(props,next);cursor=0;tree=exports.default(props);return tree;};
 const nodes=()=>{const all=[];function visit(node){if(!node||typeof node!=='object')return;all.push(node);React.Children.forEach(node.props?.children,visit);}visit(tree);return all;};
 return {calls,render,nodes,async start(){render();cleanup=effects.shift()();await new Promise(setImmediate);},
  retire(){cleanup();},release(){releaseGet();},releaseSync(){releaseSync();},async finish(){await new Promise(setImmediate);render();}};
}
test('mounted desktop result consumes real fetchAuth JSON objects and preserves authenticated POST transport',async()=>{
 const ui=mount();await ui.start();await ui.finish();
 const value=ui.nodes().find(node=>node.props?.className?.includes('tabular-nums'));
 assert.equal(value.props.children,'€ 200,00');
 assert.deepEqual(ui.calls.map(call=>call.options.method||'GET'),['GET','POST']);
 for(const call of ui.calls){assert.equal(call.options.credentials,'include');assert.equal(call.options.cache,'no-store');}
 assert.equal(ui.calls[1].options.headers['x-csrf-token'],'local-csrf');
 ui.retire();
});
test('retired desktop selection cannot start a cache sync after its pending authenticated GET',async()=>{
 const ui=mount({holdGet:true});await ui.start();ui.retire();ui.release();await ui.finish();
 assert.equal(ui.calls.length,1);assert.equal(ui.calls[0].options.method||'GET','GET');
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

test('mounted result is visible before a delayed POST finishes',async()=>{
 const ui=mount({holdSync:true,getResult:{...base,status:'stale',sync_required:true},result:{status:'unavailable',reason:'account_changed'}});
 await ui.start();await ui.finish();
 assert.equal(ui.nodes().find(node=>node.props?.className?.includes('tabular-nums')).props.children,'€ 200,00');
 ui.releaseSync();await ui.finish();
 assert.equal(ui.nodes().find(node=>node.props?.className?.includes('tabular-nums')).props.children,'—');
 ui.retire();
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

// An account change within the same owner is a new selection, not a result reuse.
test('changing account before an authenticated read completes hides old account and prevents its sync',async()=>{
 const ui=mount({holdGet:true});await ui.start();ui.render({connectionId:8,credentialVersion:2});
 ui.release();await ui.finish();
 assert.equal(ui.calls.length,1);
 assert.ok(ui.calls[0].url.includes('broker_connection_id=7&broker_credential_version=1'));
 const value=ui.nodes().find(node=>node.props?.className?.includes('tabular-nums'));
 assert.equal(value.props.children,'—');ui.retire();
});
