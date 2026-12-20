import { test } from 'node:test';
import assert from 'node:assert/strict';
import { appendConversationSuffix as nativeAppend, hasUnseenConversationReview as nativeReview } from '../src/services/conversationSync.ts';
import { appendConversationSuffix as webAppend, hasUnseenConversationReview as webReview } from '../../frontend/fomoofficer-web/lib/conversationSync.mjs';
import { mergeTradeHead as nativeMerge } from '../src/services/tradePageSync.ts';
import { mergeTradeHead as webMerge } from '../../frontend/fomoofficer-web/lib/tradePageSync.mjs';
import { createForegroundReadLoop as nativeLoop } from '../src/services/foregroundReadLoop.ts';
import { createForegroundReadLoop as webLoop } from '../../frontend/fomoofficer-web/lib/foregroundReadLoop.mjs';
for (const [platform, append, merge, loop] of [['native', nativeAppend, nativeMerge, nativeLoop], ['web', webAppend, webMerge, webLoop]]) {
  test(`${platform}: append remote turns without altering local rich cards or repeated text`, () => {
    const local = [{role:'user',text:'Okay'}, {role:'assistant',text:'Okay', feedback:'up'}];
    const remote = [...local, {role:'user',text:'Okay'}, {role:'assistant',text:'New answer'}];
    const result = append(local, remote);
    assert.equal(result.length, 4); assert.equal(result[1], local[1]);
    assert.equal(append(result, remote), result);
    assert.equal(append(result, remote.slice(0, 3)), result);
    assert.equal(append(local, [{role:'user',text:'Other'}, ...remote]), local);
    const optimistic = [...local, {role:'user',text:'unsaved'}];
    assert.equal(append(optimistic, remote), optimistic);
  });
  test(`${platform}: refresh trade head keeps >100 loaded trades and correct next offset`, () => {
    const loaded=Array.from({length:150},(_,i)=>({id:200-i}));
    const head={items:Array.from({length:50},(_,i)=>({id:205-i})),has_more:true,next_offset:50};
    const result=merge(loaded,head);
    assert.equal(result.items.length,155); assert.equal(result.next_offset,155);
    assert.equal(new Set(result.items.map(x=>x.id)).size,155);
    assert.equal(result.items.at(-1).id,51);
    assert.deepEqual(merge(result.items,head),result);
    assert.deepEqual(merge(loaded,{items:[],has_more:false,next_offset:null}).items,[]);
  });
  test(`${platform}: focus/resume serialize reads, pause hidden, back off errors and retire`, async () => {
    let visible=true; let calls=0; let resolve; const scheduled=new Map(); let counter=0;
    const scheduler={schedule:(callback,delay)=>{const id=++counter;scheduled.set(id,{callback,delay});return id;},cancel:id=>scheduled.delete(id)};
    const instance=loop({read:()=>{calls++;return new Promise(r=>{resolve=r;});},visible:()=>visible,intervalMs:4000,...scheduler});
    instance.resume();instance.resume();assert.equal(calls,1);
    resolve();await new Promise(r=>setImmediate(r));assert.equal(scheduled.size,1);
    visible=false;instance.resume();assert.equal(scheduled.size,0);
    visible=true;instance.resume();assert.equal(calls,2);instance.stop();resolve();await new Promise(r=>setImmediate(r));assert.equal(scheduled.size,0);
    instance.resume();assert.equal(calls,2);
    const failure=loop({read:async()=>{throw Error('offline');},visible:()=>true,intervalMs:4000,...scheduler});
    failure.resume();await new Promise(r=>setImmediate(r));assert.equal([...scheduled.values()][0].delay,8000);failure.stop();assert.equal(scheduled.size,0);
  });
}

for (const [platform, unseen] of [['native', nativeReview], ['web', webReview]]) {
  test(`${platform}: historical reviews permit plain suffix, unseen reviews require explicit reopen`, () => {
    const history=[{role:'user',content:'Create a plan'}, {role:'assistant',content:'Which market?',guided_draft:{requested_slot:'market'}}];
    const remote=[...history,{role:'user',content:'Hello'}, {role:'assistant',content:'Hello back'}];
    assert.equal(unseen(2,remote),false);
    assert.equal(unseen(0,remote),true);
    assert.equal(unseen(2,[...history,{role:'assistant',content:'Review this',pending_proposal:{proposal_id:'owner-bound'}}]),true);
    assert.equal(unseen(2,[...history,{role:'assistant',content:'   ',guided_draft:{}}]),false);
  });
}
