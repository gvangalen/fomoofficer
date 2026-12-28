import test from 'node:test';
import assert from 'node:assert/strict';
import {readBrokerAccountResult} from '../lib/brokerAccountPerformance.mjs';
import {validBrokerBinding,isManualOrderExecutionBlocked} from '../lib/bot/manualOrderReadiness.mjs';

test('account result GET and optional sync use the same explicit account epoch',async()=>{
 const paths=[];
 const result=await readBrokerAccountResult(async(path,options)=>{
  paths.push([path,options.method]);return {status:'not_started',sync_required:!options.method};
 },()=>true,new AbortController().signal,undefined,{connectionId:7,credentialVersion:3});
 assert.deepEqual(paths,[['/api/portfolio/account-performance?broker_connection_id=7&broker_credential_version=3',undefined],['/api/portfolio/account-performance/sync?broker_connection_id=7&broker_credential_version=3','POST']]);
 assert.equal(result.sync_required,false);
});
test('an account selection retired during GET cannot start a sync or publish',async()=>{
 let resolve;let calls=0;let current=true;let published=false;
 const pending=readBrokerAccountResult(()=>{calls++;return new Promise(done=>{resolve=done;});},()=>current,new AbortController().signal,()=>{published=true;},{connectionId:7,credentialVersion:1});
 current=false;resolve({sync_required:true});assert.equal(await pending,null);assert.equal(calls,1);assert.equal(published,false);
});
test('partial or invalid account selection never becomes a default-account request',async()=>{
 for(const account of [{connectionId:1},{connectionId:0,credentialVersion:1},{connectionId:1,credentialVersion:'1'},{connectionId:1,credentialVersion:true}]){
  await assert.rejects(readBrokerAccountResult(()=>{assert.fail('no request');},()=>true,new AbortController().signal,undefined,account),/invalid_broker_selection/);
 }
});
test('new Live previews require a positive owner-selected EU account epoch',()=>{
 const binding={broker_connection_id:7,broker_credential_version:2,broker_name:'bybit',broker_region:'eu'};
 const preview={ok:true,is_live:true,requires_broker_binding:true,broker_binding:binding};
 assert.equal(validBrokerBinding(binding),true);assert.equal(isManualOrderExecutionBlocked(preview),false);
 for(const change of [{broker_connection_id:0},{broker_credential_version:null},{broker_region:'global'},{broker_name:'binance'},{broker_connection_id:true}]) assert.equal(isManualOrderExecutionBlocked({...preview,broker_binding:{...binding,...change}}),true);
 assert.equal(isManualOrderExecutionBlocked({...preview,broker_binding:null}),true);
});
