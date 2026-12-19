import assert from 'node:assert/strict';
import { test } from 'node:test';
import { orderReviewReady, reviewedOrderPayload } from '../src/services/manualOrderReview.ts';
const paper={ok:true,blocked:false,is_live:false,price:65000,quantity:0.001,price_currency:'EUR',paper_preview_token:'server-snapshot'};
const live={...paper,is_live:true,paper_preview_token:undefined,preflight_record_persisted:true,preflight_record_id:'checkpoint'};
test('Paper confirmation requires a complete server priced snapshot',()=>{
 assert.equal(orderReviewReady(paper,false,true),true);
 for(const change of [{ok:false},{ok:undefined},{blocked:true},{is_live:true},{paper_preview_token:''},{price:NaN},{quantity:0},{price_currency:'USDT'},{code:'EXACT_MARKET_EXECUTION_PENDING'}]) assert.equal(orderReviewReady({...paper,...change},false,true),false);
});
test('Live exact order cannot bypass execution gate or persisted checkpoint',()=>{
 assert.equal(orderReviewReady({...live,blocked:true,code:'EXACT_MARKET_EXECUTION_PENDING'},true,true),false);
 assert.equal(orderReviewReady({...live,preflight_record_persisted:false},true,true),false);
 assert.equal(orderReviewReady({...live,preflight_record_id:undefined},true,true),false);
 assert.equal(orderReviewReady(live,true,true),true);
});
test('execution uses reviewed server values and preserves exact retry identity',()=>{
 const intent={bot_id:7,symbol:'BTC',side:'buy',price:1,quantity:5,price_currency:'USDT',idempotency_key:'one-intent',risk_acknowledged:false,setup_block_acknowledged:false,missing_indicator_acknowledged:true};
 const payload=reviewedOrderPayload(intent,{...paper,gross_eur:65});
 assert.equal(payload.price,65000);assert.equal(payload.quantity,0.001);assert.equal(payload.price_currency,'EUR');assert.equal(payload.paper_preview_token,'server-snapshot');assert.equal(payload.idempotency_key,'one-intent');assert.equal(payload.value_eur,65);assert.equal(payload.missing_indicator_acknowledged,true);
});

import { terminalManualOrder, parsePendingManualOrder } from '../src/services/manualOrderRecovery.ts';
test('lost, sent and partial responses cannot release the pending order',()=>{
 for(const state of [undefined,null,'sending','sent','partially_filled','partial','unknown_exchange_state','unresolved','matched_unreconciled','failed']) assert.equal(terminalManualOrder(state),false);
 for(const state of ['filled','rejected','cancelled','canceled']) assert.equal(terminalManualOrder(state),true);
 assert.deepEqual(parsePendingManualOrder('{"idempotencyKey":"persisted-intent","orderId":null}'),{idempotencyKey:'persisted-intent',orderId:null});
 for(const value of ['null','{}','{"idempotencyKey":"short","orderId":1}','{"idempotencyKey":"persisted-intent","orderId":-1}']) assert.throws(()=>parsePendingManualOrder(value));
});

import { acquireManualOrder, releaseManualOrder } from '../src/services/manualOrderCoordinator.ts';
test('two mounted panels for the same owner/bot cannot both submit',()=>{
 assert.equal(acquireManualOrder('owner1_bot1'),true);
 assert.equal(acquireManualOrder('owner1_bot1'),false);
 assert.equal(acquireManualOrder('owner1_bot2'),true);
 releaseManualOrder('owner1_bot1');assert.equal(acquireManualOrder('owner1_bot1'),true);
 releaseManualOrder('owner1_bot1');releaseManualOrder('owner1_bot2');
});
