import assert from 'node:assert/strict';
import { test } from 'node:test';
import { exactIndicatorScope, indicatorCatalog, indicatorWrite } from '../src/services/indicatorManagerModel.ts';
const rules = Array.from({ length: 5 }, (_, i) => ({ range_min: i * 20, range_max: (i + 1) * 20, score: i * 25, trend: ['low', 'neutral', null, 'active', 'high'][i], interpretation: `existing-${i}`, action: null }));
const config = { indicator: 'rsi', category: 'technical', score_mode: 'custom', weight: 1, rules };
test('exact pair and market ID stay distinct and invalid scopes are rejected', () => {
  assert.deepEqual(exactIndicatorScope(12, 'technical', 'ETH/USDT'), { market_id: 12, category: 'technical', symbol: 'ETH', quote_currency: 'USDT' });
  assert.notDeepEqual(exactIndicatorScope(12, 'technical', 'BTC/EUR'), exactIndicatorScope(13, 'technical', 'BTC/USDT'));
  for (const id of [0, -1, 1.1, NaN]) assert.throws(() => exactIndicatorScope(id, 'technical', 'BTC/EUR'));
  assert.throws(() => exactIndicatorScope(1, 'technical', 'BTC'));
});
test('catalog uses supported server entries and enforces asset restrictions', () => {
  assert.deepEqual(indicatorCatalog([{ name: 'dxy', display_name: 'Dollar' }, { name: 'mvrv', asset_symbols: ['BTC'] }, { name: 'retired', active: false }, { name: 'dxy' }], 'ETH'), [{ name: 'dxy', label: 'Dollar' }]);
  assert.throws(() => indicatorCatalog(Array(257).fill({ name: 'rsi' }), 'BTC'));
});
test('weight-only edits preserve every original custom rule without replacement', () => {
  const payload = indicatorWrite(42, 'technical', 'rsi', 'edit', config, '0,6');
  assert.equal(payload.market_id, 42); assert.equal(payload.mode, 'edit'); assert.equal(payload.weight, 0.6);
  assert.deepEqual(payload.rules, rules); assert.notEqual(payload.rules[0], rules[0]);
  assert.deepEqual(config.rules, rules);
});
test('custom edits validate bounded five-band scores and do not invent missing rules', () => {
  const edited = { ...config, rules: rules.map((r, i) => i === 1 ? { ...r, score: '35' } : r) };
  assert.equal(indicatorWrite(42, 'technical', 'rsi', 'add', edited, '2').rules[1].score, 35);
  for (const score of ['', '1.2', '-1', '101', '1e2']) assert.throws(() => indicatorWrite(42, 'technical', 'rsi', 'edit', { ...config, rules: rules.map(r => ({ ...r, score })) }, '1'));
  assert.throws(() => indicatorWrite(42, 'technical', 'rsi', 'edit', { ...config, rules: [] }, '1'));
  assert.throws(() => indicatorWrite(42, 'technical', 'rsi', 'edit', { ...config, rules: rules.map(r => ({ ...r, range_min: -1 })) }, '1'));
  assert.throws(() => indicatorWrite(42, 'technical', 'rsi', 'edit', config, '3.1'));
  assert.throws(() => indicatorWrite(42, 'macro', 'dxy', 'edit', config, '1'));
});
