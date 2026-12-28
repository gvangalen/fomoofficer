import assert from 'node:assert/strict';
import { test } from 'node:test';
import {cashPreferenceKey,confirmedAllocationGoal,parseAllocationGoal,validAllocation} from '../src/services/portfolioPreferences.ts';
test('Live and Paper cash writes have isolated preference keys',()=>{assert.equal(cashPreferenceKey('live'),'live_cash_alert_below_pct');assert.equal(cashPreferenceKey('paper'),'paper_cash_alert_below_pct');});
test('explicit confirmed goal roundtrips desktop format without reweighting BTC preference',()=>{const allocation={cash:15,stocks:5,crypto:80};assert.deepEqual(parseAllocationGoal(confirmedAllocationGoal(allocation)),allocation);});
test('incomplete, fractional, negative and over100 allocations cannot be confirmed',()=>{for(const allocation of [{cash:15,stocks:60,crypto:20},{cash:NaN,stocks:20,crypto:80},{cash:-1,stocks:21,crypto:80},{cash:0.5,stocks:19.5,crypto:80}]){assert.equal(validAllocation(allocation),false);assert.throws(()=>confirmedAllocationGoal(allocation));}assert.equal(parseAllocationGoal('My preference is bitcoin'),null);});
