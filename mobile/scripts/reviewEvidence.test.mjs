import assert from 'node:assert/strict';
import {test} from 'node:test';
import {MAX_SCREENSHOT_BYTES,validateScreenshot,spotReviewPayload,derivativeReviewPayload,reviewOperationKey,reflectionReviewIds,orderedReviewMessages,reviewDestinationId} from '../src/services/reviewEvidence.ts';
const key=reviewOperationKey();
test('PNG upload rejects non-PNG and oversized buffers before transport',()=>{
 const png=new Uint8Array(24);png.set([137,80,78,71,13,10,26,10]);assert.equal(validateScreenshot(png),png);
 assert.throws(()=>validateScreenshot(new TextEncoder().encode('not a PNG')));
 const large=new Uint8Array(MAX_SCREENSHOT_BYTES+1);large.set(png);assert.throws(()=>validateScreenshot(large));
});
test('spot review needs both independent attestations and exact distinct evidence IDs',()=>{
 const p=spotReviewPayload([1,2],true,true,key);assert.deepEqual(p.fill_ids,[1,2]);assert.equal(p.idempotency_key,key);
 for(const ids of [[1],[1,1],[1,NaN],[1,-1],Array.from({length:501},(_,i)=>i+1)])assert.throws(()=>spotReviewPayload(ids,true,true,key));
 assert.throws(()=>spotReviewPayload([1,2],false,true,key));assert.throws(()=>spotReviewPayload([1,2],true,false,key));assert.throws(()=>spotReviewPayload([1,2],true,true,'bad-key'));
 assert.equal(spotReviewPayload([1,2],true,true,key).idempotency_key,p.idempotency_key);
});
test('derivative identity, all evidence slices and cursor survive review creation',()=>{
 const ep={source_id:7,category:'linear',symbol:'BTCUSDT',position_idx:1,episode_key:'a'.repeat(64),execution_preview:[{id:1},{id:2}],slices:[{id:1},{id:2}],evidence_page_before:{before_at:'2026-01-01T00:00:00Z',before_id:44}};
 const p=derivativeReviewPayload(ep,true,key);assert.equal(p.before_id,44);assert.equal(p.episode_key,'a'.repeat(64));assert.equal(p.position_idx,1);assert.equal(p.idempotency_key,key);
 assert.throws(()=>derivativeReviewPayload(ep,false,key));for(const patch of [{source_id:0},{category:'spot'},{position_idx:9},{episode_key:''},{execution_preview:[]},{slices:[]}])assert.throws(()=>derivativeReviewPayload({...ep,...patch},true,key));
});

test('weekly review links only use explicit review identities',()=>{assert.deepEqual(reflectionReviewIds({id:900,patterns:[{review_ids:[1,2,-1,'3']},{review_id:2},{review_id:4}]}),[1,2,4]);});
test('review messages merge chronologically without duplicate evidence pages',()=>{assert.deepEqual(orderedReviewMessages([{id:4},{id:2},{id:3},{id:2}]),[{id:2},{id:3},{id:4}]);});

test('review notifications open the exact owner-checked review, never a conflicting subject',()=>{assert.equal(reviewDestinationId({subject_type:'trade_review',subject_id:'91',evidence:{review_id:91}}),91);assert.equal(reviewDestinationId({subject_type:'trade_review',subject_id:'92',evidence:{review_id:91}}),undefined);assert.equal(reviewDestinationId({subject_type:'report',subject_id:'91'}),undefined);assert.equal(reviewDestinationId({subject_type:'trade_review',subject_id:'1.5'}),undefined);});
