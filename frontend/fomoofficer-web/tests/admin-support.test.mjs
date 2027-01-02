import assert from 'node:assert/strict';
import test from 'node:test';
import { readFile } from 'node:fs/promises';
import { createSupportApi, supportActions, supportInbox, supportItem, supportPlainText, validSupportDraft, confirmSupportDiscard } from '../lib/supportInbox.mjs';
const id='11111111-2222-4333-8444-555555555555';
const item={id,sender:'customer@example.test',subject:'Question',received_at:'2027-01-01T10:00:00Z',phase:'draft',version:2};
const detail={...item,body:'Plain message',draft:'Reviewed answer',draft_source:'owner',topic:'general',sent_at:null};
const inbox={items:[item],has_more:false,mailbox_ready:true,send_ready:true};
test('support contract refuses malformed IDs, unbounded payloads and false readiness',()=>{
 assert.deepEqual(supportItem(detail,true),detail); assert.deepEqual(supportInbox(inbox),inbox);
 for(const change of [{id:'private/secret'},{version:true},{phase:'unknown'},{received_at:'not a date'},{sender:'x'.repeat(513)}]) assert.throws(()=>supportItem({...detail,...change},true));
 for(const change of [{draft:42},{body:null},{draft_source:'model'},{topic:'unsafe'},{sent_at:'invalid'}]) assert.throws(()=>supportItem({...detail,...change},true));
 for(const change of [{send_ready:1},{mailbox_ready:null},{items:[item,item]}]) assert.throws(()=>supportInbox({...inbox,...change}));
});
test('save, approval and send are separate and any edit invalidates approval, including a reverted edit',()=>{
 assert.equal(supportActions(detail,detail.draft,true).send,false);
 assert.equal(supportActions(detail,detail.draft,true).approve,true);
 assert.equal(supportActions(detail,'changed',true).approve,false);
 const approved={...detail,phase:'approved'};
 assert.equal(supportActions(approved,approved.draft,true).send,true);
 assert.equal(supportActions(approved,approved.draft,true,false,true).send,false);
 assert.equal(supportActions(approved,approved.draft,true,false,true).save,true);
 assert.equal(supportActions(approved,approved.draft,false).send,false);
 for(const phase of ['sending','sent','uncertain','blocked']) assert.equal(supportActions({...detail,phase},detail.draft,true).editable,false);
 assert.equal(supportActions(approved,approved.draft,true,true).send,false);
});
test('draft budget and invisible controls are rejected without normalizing content',()=>{
 assert.equal(validSupportDraft('één\nTwo'),true);assert.equal(validSupportDraft('x'.repeat(8000)),true);
 for(const draft of ['', '   ', 'x'.repeat(8001), 'one\r\ntwo', 'tab\ttext', 'text\u202e', 'text\u200b', null, false]) assert.equal(validSupportDraft(draft),false);
});
test('only fixed support endpoints, POST detail, no automatic write replay or URL identifiers',async()=>{
 const calls=[];const controller=new AbortController();
 const api=createSupportApi(async(path,options)=>{calls.push({path,options});return path.includes('/inbox?')?inbox:path.endsWith('/sync')?{imported:0,skipped:1}:detail;});
 await api.inbox(30,controller.signal);await api.detail(id,controller.signal);await api.sync(controller.signal);
 for(const action of ['suggest','save','approve','send']) await api.act(action,detail,'answer',controller.signal);
 assert.equal(calls[0].path,'/api/admin/support/inbox?offset=30&limit=30');
 for(const {path,options} of calls.slice(1)){
  assert.equal(path.includes(id),false);assert.equal(options.method,'POST');assert.equal(options._retry,true);assert.equal(options._csrfRetry,true);assert.equal(options.cache,'no-store');assert.equal(options.signal,controller.signal);
 }
 assert.deepEqual(JSON.parse(calls[1].options.body),{id});
 assert.deepEqual(JSON.parse(calls[4].options.body),{id,version:2,draft:'answer'});
 await assert.rejects(api.inbox(-1));await assert.rejects(api.detail('secret'));await assert.rejects(api.act('unknown',detail,''));
});
test('unknown send is not replayed by transport; errors expose no provider strings',async()=>{
 let calls=0;const api=createSupportApi(async()=>{calls++;throw Object.assign(new Error('PRIVATE_PROVIDER_SECRET'),{status:503});});
 await assert.rejects(api.act('send',detail,''));assert.equal(calls,1);
});
test('plain mail never turns remote URLs or control text into active content',()=>{
 const value=supportPlainText('<img src="https://tracker.test/a"> https://example.test/secret www.example.test\u202e');
 assert.doesNotMatch(value,/https?:|www\.|\u202e/);assert.match(value,/<img/);
});
test('private UI is gated, clears account/hidden state and renders text with separate explicit send',async()=>{
 const root=new URL('../',import.meta.url);const source=await readFile(new URL('components/admin/SupportInbox.jsx',root),'utf8');const page=await readFile(new URL('app/(protected)/admin/support/page.jsx',root),'utf8');
 assert.match(page,/SupportInbox/);assert.match(source,/tradamind:auth-scope-changed/);assert.match(source,/visibilitychange/);assert.match(source,/controller\?\.abort/);assert.match(source,/scope\.current\.epoch\+\+/);
 assert.match(source,/action === 'send' \|\| err\?\.status === 409/);assert.match(source,/supportApi\.detail\(selected.id/);
 assert.match(source,/setUncertainId\(selected.id\)/);assert.match(source,/setEdited\(true\)/);
 assert.doesNotMatch(source,/dangerouslySetInnerHTML|localStorage|sessionStorage|console\.|window\.open|mailto:|<img|<iframe|navigator\.sendBeacon/);
 assert.match(source,/onClick=\{\(\) => act\('send'\)\}/);
 const api=await readFile(new URL('lib/api/support.js',root),'utf8');assert.match(api,/createSupportApi\(fetchAuth\)/);
});
test('all support copy and phases are complete in NL, EN and DE',async()=>{
 const copies=await Promise.all(['nl','en','de'].map(async(lang)=>JSON.parse(await readFile(new URL('../dictionaries/'+lang+'.json',import.meta.url),'utf8'))));
 for(const copy of copies){assert.deepEqual(Object.keys(copy.adminSupport).sort(),Object.keys(copies[0].adminSupport).sort());for(const value of Object.values(copy.adminSupport))if(typeof value==='string')assert.ok(value.trim());assert.deepEqual(Object.keys(copy.adminSupport.phases).sort(),['approved','blocked','draft','new','sending','sent','uncertain']);assert.ok(copy.adminShell.support);}
});


test('noreply exposes only categories, dates and counts on its own empty POST', async()=>{
 const row = {ref:'Z'.repeat(184),kind:'verification',received_at:item.received_at};
 const safe = {items:[row],total:1,registrations:3,verified:1};
 const provider = {...safe,items:[{...row,subject:'DO NOT EXPORT',body:'token'}]};
 const api = createSupportApi(async(path,options)=>{
   assert.equal(path,'/api/admin/support/noreply');
   assert.equal(options.method,'POST');assert.equal(options.cache,'no-store');
   assert.deepEqual(JSON.parse(options.body),{});
   return provider;
 });
 assert.deepEqual(await api.noreply(),safe);
 for (const patch of [{total:0},{registrations:0},{verified:-1},{items:[{...row,kind:'send'}]},{items:[{...row,received_at:'invalid'}]}]) {
   await assert.rejects(createSupportApi(async()=>({...safe,...patch})).noreply());
 }
});
test('open the chosen row only via non-cacheable POST; reject any swapped or malformed detail',async()=>{
 const ref='y'.repeat(190);
 const sample={ref,kind:'report',received_at:item.received_at,sender:'sender@example.test',subject:'Failure',body:'Body'};
 const api=createSupportApi(async(path,options)=>{
   assert.equal(path,'/api/admin/support/noreply-detail');
   assert.equal(options.cache,'no-store'); assert.equal(options.method,'POST');
   assert.deepEqual(JSON.parse(options.body),{ref});
   return {...sample,raw:'never'};
 });
 assert.deepEqual(await api.noreplyDetail(ref),sample);
 await assert.rejects(api.noreplyDetail('any-uid'));
 for(const patch of [{ref:'x'.repeat(190)},{kind:'send'},{body:[]},{subject:'X'.repeat(401)},{sender:null}]) {
   await assert.rejects(createSupportApi(async()=>({...sample,...patch})).noreplyDetail(ref));
 }
});
test('noreply switches away from the editor, resets private state and drops stale requests',async()=>{
 const source=await readFile(new URL('../components/admin/SupportInbox.jsx',import.meta.url),'utf8');
 const branch=source.split('{readOnly ? <section')[1].split('</section> : <>')[0];
 assert.match(branch,/accountMail\.items/);
 assert.doesNotMatch(branch,/\bact\(|textarea|\.draft|onClick=\{sync\}|dangerouslySetInnerHTML|href=|src=/);
 assert.match(branch,/supportPlainText\(opened\.body\)/);
 assert.match(branch,/aria-expanded=/);
 assert.match(source,/setOpened\(null\); opening\.current = null/);
 assert.match(source,/if \(current\(op\)\) setOpened\(value\)/);
 assert.match(source,/setReadOnly\(false\); setAccountMail\(null\);[\s\S]*setInbox\(null\)/);
 assert.match(source,/if \(current\(op\)\) setAccountMail\(value\)/);
 assert.match(source,/if \(!canDiscard\(\)\) return;[\s\S]*setReadOnly\(true\)/);
});

test('dirty navigation preserves the draft unless discard is explicitly confirmed',()=>{
 const calls=[];let draft='unsaved answer';const navigate=(edited,answer)=>{if(!confirmSupportDiscard(edited,message=>{calls.push(message);return answer;},'TRANSLATED_DISCARD'))return;draft='';};
 navigate(true,false);assert.equal(draft,'unsaved answer');assert.deepEqual(calls,['TRANSLATED_DISCARD']);
 navigate(true,undefined);assert.equal(draft,'unsaved answer');
 navigate(true,1);assert.equal(draft,'unsaved answer');
 navigate(true,true);assert.equal(draft,'');
 calls.length=0;assert.equal(confirmSupportDiscard(false,()=>{throw new Error('must not prompt');},'unused'),true);assert.equal(calls.length,0);
});
test('message, refresh, paging, sync and back share discard guard; privacy reset never prompts',async()=>{
 const source=await readFile(new URL('../components/admin/SupportInbox.jsx',import.meta.url),'utf8');
 for(const name of ['loadInbox','openMessage','sync']) assert.match(source,new RegExp('async function '+name+'\\([^]*?if \\(!canDiscard\\(\\)\\) return;'));
 assert.match(source,/const backToInbox = \(\) => \{\s*if \(!canDiscard\(\)\) return;/);
 assert.match(source,/onClick=\{backToInbox\}/);
 const reset=source.slice(source.indexOf('const clearPrivate'),source.indexOf('const canDiscard'));assert.doesNotMatch(reset,/confirm|canDiscard/);
 assert.match(source,/void readInbox\(0, true\)/);
 assert.match(source,/collect && value\.mailbox_ready[\s\S]*await supportApi\.sync\(op\.controller\.signal\)/);
 assert.doesNotMatch(source.slice(source.indexOf('async function readInbox'),source.indexOf('async function openMessage')),/\.act\(|approve\(|\.send\(/);
 assert.match(source,/syncSummary\.skipped\.toLocaleString\(locale\)/);
 assert.match(source,/if \(current\(op\)\) setError\(errorKind\(err\)\)/);
 assert.match(source,/\['sending', 'uncertain'\]\.includes\(detail\.phase\)[^]*?c\.uncertain/);
});
