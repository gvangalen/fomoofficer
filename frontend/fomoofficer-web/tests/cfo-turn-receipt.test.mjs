import test from 'node:test';
import assert from 'node:assert/strict';
import { turnReceipt } from '../lib/finnTurnReceipt.mjs';

const run = { run_id:'r1', status:'completed', completed_at:'2026-12-31T12:05:12.123456Z',
  response:{content:'**PRIVATE** ü\nX'} };
const mounted = {isConnected:true, textContent:'PRIVATE ü\nX'};

test('commit requires exact run, timestamp and mounted node, with no replay or private body', () => {
  const calls = [];
  const commit = turnReceipt(run, 'r1', (...args)=>calls.push(args));
  commit(null, 'r1', run.response.content);
  commit({...mounted,isConnected:false},'r1',run.response.content);
  commit(mounted,'r2',run.response.content);
  assert.deepEqual(calls, []);
  commit(mounted,'r1',run.response.content);
  commit(mounted,'r1','other');
  assert.deepEqual(calls,[['r1',{surface:'web',equal:true,completed_at:run.completed_at}]]);
});

test('trim, truncation and stale transport are distinguishable from missing evidence', () => {
  for (const [node, raw] of [[{...mounted,textContent:'PRIVATE'},run.response.content],[mounted,run.response.content+' ']]) {
    let fact;
    turnReceipt(run,'r1',(_,v)=>{fact=v;})(node,'r1',raw);
    assert.equal(fact.equal,false);
  }
  for(const partial of [{status:'processing'},{completed_at:null},{run_id:'r2'},{response:null}]) {
    assert.equal(turnReceipt({...run,...partial},'r1',()=>{}),undefined);
  }
  assert.doesNotThrow(()=>turnReceipt(run,'r1',()=>{throw new Error('offline');})(mounted,'r1',run.response.content));
});

test('a clarification can mount and count once, with the original terminal binding', () => {
  const flags = [];
  const commit = turnReceipt({...run,status:'clarification_required'},'r1',(_,v)=>flags.push(v));
  commit(null,'r1',run.response.content);
  commit(mounted,'r2',run.response.content);
  assert.deepEqual(flags, []);
  commit(mounted,'r1',run.response.content);
  commit(mounted,'r1',run.response.content);
  assert.deepEqual(flags,[{surface:'web',equal:true,completed_at:run.completed_at}]);
});
