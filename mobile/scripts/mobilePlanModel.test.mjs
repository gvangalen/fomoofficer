import assert from 'node:assert/strict';
import { test } from 'node:test';
import { setupPlanPayload, strategyPlanPayload, strategyExecutionPayload, assertPlanUnchanged } from '../src/services/mobilePlanModel.ts';
const draft = {name:'Mijn BTC plan',symbol:'BTC',quote:'USDT',type:'dca',timeframe:'1D',conditions:'range',min:'26',max:'45',frequency:'weekly',trigger:'calendar',day:'3',planning:'change'};
test('new exact-pair setup maps benchmark bounds and weekly calendar without activating trading',()=>{
 const p=setupPlanPayload(draft,false); assert.equal(p.symbol,'BTC');assert.equal(p.quote_currency,'USDT');assert.equal(p.dca_day,3);assert.equal(p.min_benchmark_score,26);assert.equal(p.max_benchmark_score,45);assert.equal(p.dca_month_day,null);assert.equal(p.min_market_score,null);assert.equal(p.active,undefined);
});
test('name-only edit preserves absent/partial/legacy score conditions and calendar',()=>{
 const p=setupPlanPayload({...draft,conditions:'preserve',planning:'preserve'},true);
 assert.deepEqual(p,{name:draft.name,setup_type:'dca',timeframe:'1D'});
});
test('explicit score replacement clears legacy bounds; off allowed only for DCA',()=>{
 const p=setupPlanPayload({...draft,conditions:'off'},true);assert.equal(p.min_benchmark_score,null);assert.equal(p.max_macro_score,null);
 assert.throws(()=>setupPlanPayload({...draft,type:'trade',conditions:'off'},false));
 assert.throws(()=>setupPlanPayload({...draft,min:'80',max:'20'},false));
});
test('calendar switch clears old days; monthly and benchmark scheduling retain exact semantics',()=>{
 assert.equal(setupPlanPayload({...draft,frequency:'monthly',day:'31'},true).dca_month_day,31);
 const p=setupPlanPayload({...draft,trigger:'benchmark'},true);assert.equal(p.dca_trigger_mode,'benchmark');assert.equal(p.dca_day,null);assert.equal(p.dca_month_day,null);
 for(const values of [{day:'1.5'},{frequency:'monthly',day:'32'},{frequency:'forever'},{trigger:'unknown'},{timeframe:'99D'}]) assert.throws(()=>setupPlanPayload({...draft,...values},false));
});
test('new strategy is fixed and only saved; editing leaves custom curve and mode untouched',()=>{
 const d={name:'DCA budget',amount:'125,5'};const parent={id:7,setup_type:'dca'};
 assert.deepEqual(strategyPlanPayload(d,parent,false),{name:'DCA budget',base_amount:125.5,setup_id:7,setup_type:'dca',execution_mode:'fixed',dca_amount_semantics:'planned_exact'});
 assert.deepEqual(strategyPlanPayload(d,parent,true),{name:'DCA budget',base_amount:125.5});
});
test('trade strategy requires explicit currency and valid long risk levels',()=>{
 const d={name:'Trade',amount:'100',currency:'USDT',entry:'100',stop:'90',targets:'110;120'};const parent={id:8,setup_type:'trade'};
 const p=strategyPlanPayload(d,parent,false);assert.equal(p.price_currency,'USDT');assert.deepEqual(p.targets,[110,120]);
 for(const change of [{stop:'101'},{targets:'99'},{entry:'NaN'},{amount:'0'},{currency:''},{targets:'110;'}])assert.throws(()=>strategyPlanPayload({...d,...change},parent,false));
});
test('conflict guard rejects stale edit without dropping unrelated existing fields',()=>{
 assert.doesNotThrow(()=>assertPlanUnchanged({name:'A',min:null},{name:'A'},['name','min']));
 assert.throws(()=>assertPlanUnchanged({name:'A',targets:[1,2]},{name:'B',targets:[1,2]},['name','targets']));
 assert.throws(()=>assertPlanUnchanged({targets:[1,2]},{targets:[1,3]},['targets']));
});

test('explicit curve editing validates points and preserves untouched settings',()=>{
 assert.deepEqual(strategyExecutionPayload({execution:'preserve'}),{});
 assert.equal(strategyExecutionPayload({execution:'fixed'}).decision_curve,null);
 const d={execution:'custom',curveName:'BTC sizing',curvePoints:'80:0.5;20:1.5'};
 const p=strategyExecutionPayload(d);assert.deepEqual(p.decision_curve.points,[{x:20,y:1.5},{x:80,y:0.5}]);assert.equal(p.decision_curve_id,null);
 for(const curvePoints of ['20:1;20:2','-1:1;80:1','20:4;80:1','20:1','20:1;NaN:2','20:1:2;80:1']) assert.throws(()=>strategyExecutionPayload({...d,curvePoints}));
});

test('all score dimensions support partial bounds without silently retaining old conditions',()=>{
 const p=setupPlanPayload({...draft,conditions:'custom',min_macro:'20',max_technical:'80'},true);
 assert.equal(p.min_macro_score,20);assert.equal(p.max_technical_score,80);assert.equal(p.min_benchmark_score,null);assert.equal(p.max_market_score,null);
 assert.throws(()=>setupPlanPayload({...draft,conditions:'custom'},true));
 assert.throws(()=>setupPlanPayload({...draft,conditions:'custom',min_market:'90',max_market:'20'},true));
});

test('Smart DCA curve uses benchmark source while other strategies use market score',()=>{
 const d={name:'DCA',amount:'100',execution:'custom',curveName:'Curve',curvePoints:'0:1.5;25.5:1.25;45.5:1;60.5:0.75;75.5:0.5'};
 assert.equal(strategyPlanPayload(d,{id:7,setup_type:'dca'},false).decision_curve.input,'benchmark_score');
 assert.equal(strategyExecutionPayload(d,'trade').decision_curve.input,'market_score');
});

test('DCA only writes the canonical five step zones and rejects invalid amount plans',()=>{
 const d={name:'DCA',amount:'100',execution:'custom',curveName:'DCA curve',curvePoints:'0:1.5;25.5:1.25;45.5:1;60.5:0.75;75.5:0.5'};
 const p=strategyPlanPayload(d,{id:7,setup_type:'dca'},false);
 assert.equal(p.dca_amount_semantics,'planned_exact');assert.deepEqual(p.decision_curve,{input:'benchmark_score',weights_policy:'current_market_benchmark_weights',interpolation:'step',min_multiplier:0.05,max_multiplier:3,points:[{x:0,y:1.5},{x:25.5,y:1.25},{x:45.5,y:1},{x:60.5,y:0.75},{x:75.5,y:0.5}]});
 for(const curvePoints of ['20:1;80:0.5','0:1;25.5:2;45.5:1;60.5:0.75;75.5:0.5','0:0;25.5:1;45.5:1;60.5:1;75.5:1']) assert.throws(()=>strategyPlanPayload({...d,curvePoints},{id:7,setup_type:'dca'},true));
 assert.throws(()=>strategyPlanPayload({...d,execution:'fixed'},{id:7,setup_type:'dca',dca_trigger_mode:'benchmark'},false));
 assert.throws(()=>strategyPlanPayload(d,{id:7,setup_type:'dca',min_investment:60},false));
});
