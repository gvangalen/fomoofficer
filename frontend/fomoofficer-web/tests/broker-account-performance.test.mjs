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
function mount({holdGet=false,result=base}={}){
 const calls=[],state=[],effects=[];let cursor=0,tree,releaseGet,cleanup;
 const context={AbortController,Headers,Promise,Error,JSON,Object,String,
  IS_NATIVE_APP:false,API_BASE_URL:'https://local-fixture.invalid',
  suppressDiagnosticConsentRawLog:()=>false,console:{warn(){},log(){},error(){}},
  getCsrfToken:()=> 'local-csrf',ensureCsrfCookie:async()=>true,buildAuthHeaders:()=>new Headers({'X-CSRF-Token':'local-csrf'}),
  apiRefresh:async()=>({success:false}),
  fetch:async(url,options)=>{
   calls.push({url,options});
   if(holdGet&&options.method!=='POST')await new Promise(resolve=>{releaseGet=resolve;});
   return {ok:true,status:200,headers:new Headers({'content-type':'application/json'}),
    json:async()=>options.method==='POST'?result:{sync_required:true}};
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
 const render=()=>{cursor=0;tree=exports.default({ownerId:1,locale:'nl'});return tree;};
 const nodes=()=>{const all=[];function visit(node){if(!node||typeof node!=='object')return;all.push(node);React.Children.forEach(node.props?.children,visit);}visit(tree);return all;};
 return {calls,render,nodes,async start(){render();cleanup=effects.shift()();await new Promise(setImmediate);},
  retire(){cleanup();},release(){releaseGet();},async finish(){await new Promise(setImmediate);render();}};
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
