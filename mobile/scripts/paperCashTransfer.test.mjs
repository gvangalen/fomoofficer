import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createPaperTransferController, paperTransferBots, paperTransferAmount, validatePaperTransfer, PAPER_TRANSFER_PATH, PAPER_TRANSFER_CONFIRM } from '../src/services/paperCashTransfer.ts';
const bots=[{bot_id:11,name:'Bron',is_live:false,cash_eur:100},{bot_id:12,name:'Doel',is_live:false,cash_eur:null},{bot_id:13,name:'Live',is_live:true,cash_eur:1000}];
const context={ownerId:7,summaryOwnerId:7,environment:'paper',summaryEnvironment:'paper',bots};
const draft={source:11,target:12,amount:'12,34',confirmed:true};
test('Paper choices reject live, unknown-owner and stale environment summaries',()=>{
 assert.deepEqual(paperTransferBots(context).map(bot=>bot.bot_id),[11,12]);
 for(const c of [{ownerId:null},{summaryOwnerId:8},{environment:'live'},{summaryEnvironment:'live'},{summaryEnvironment:null}])assert.deepEqual(paperTransferBots({...context,...c}),[]);
 assert.equal(PAPER_TRANSFER_CONFIRM,'Ik bevestig dat dit bedrag uit de bestaande Paper-kas van de bronbot komt.');
});
test('positive two-decimal amounts and known source cash are mandatory',()=>{
 assert.deepEqual(validatePaperTransfer(context,draft),{source_bot_id:11,target_bot_id:12,amount_eur:12.34});
 for(const amount of ['0','-1','1.001','1e2','Infinity','NaN',' 1','1.','100.01',''])assert.throws(()=>validatePaperTransfer(context,{...draft,amount}));
 assert.equal(paperTransferAmount('12.30'),12.3);
 for(const change of [{source:12,target:11},{source:13},{target:13},{target:11},{confirmed:false}])assert.throws(()=>validatePaperTransfer(context,{...draft,...change}));
 for(const cash_eur of [null,NaN,Infinity,-10])assert.throws(()=>validatePaperTransfer({...context,bots:[{...bots[0],cash_eur},bots[1]]},draft));
});
test('actual API mock receives exact payload; network retry retains key, success starts a new operation',async()=>{
 const calls=[];let fail=true;let serial=0;
 const controller=createPaperTransferController(7,async(path,payload)=>{calls.push({path,payload:{...payload}});if(fail)throw Error('network');},()=>`synthetic-operation-${++serial}`);
 await assert.rejects(controller.submit(context,draft),/network/);
 controller.changed({...draft,amount:'12.34',confirmed:false}); // equivalent immutable payload retains key
 fail=false;await controller.submit(context,draft);
 assert.equal(calls[0].path,PAPER_TRANSFER_PATH);assert.deepEqual(calls[0].payload,{source_bot_id:11,target_bot_id:12,amount_eur:12.34,idempotency_key:'synthetic-operation-1'});
 assert.deepEqual(calls[1].payload,calls[0].payload);
 await controller.submit(context,draft);assert.equal(calls[2].payload.idempotency_key,'synthetic-operation-2');
});
test('concurrent taps and edits while pending cannot issue another write',async()=>{
 let resolve;const calls=[];const controller=createPaperTransferController(7,async(path,payload)=>{calls.push(payload);await new Promise(r=>{resolve=r;});},()=> 'synthetic-operation-lock');
 const first=controller.submit(context,draft);
 await assert.rejects(controller.submit(context,draft),/verwerkt/);assert.equal(controller.changed({...draft,amount:'20'}),false);assert.equal(calls.length,1);
 resolve();await first;
});
test('conscious payload edit invalidates retry key; foreign owner/live submissions never reach transport',async()=>{
 const calls=[];let n=0;const controller=createPaperTransferController(7,async(path,payload)=>{calls.push(payload);throw Error('network');},()=>`synthetic-operation-${++n}`);
 await assert.rejects(controller.submit(context,draft));controller.changed({...draft,amount:'20'});
 await assert.rejects(controller.submit(context,{...draft,amount:'20'}));assert.notEqual(calls[0].idempotency_key,calls[1].idempotency_key);
 for(const c of [{ownerId:8,summaryOwnerId:8},{environment:'live'},{summaryOwnerId:8}])await assert.rejects(controller.submit({...context,...c},draft));assert.equal(calls.length,2);
});
