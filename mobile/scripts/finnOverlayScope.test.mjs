import assert from 'node:assert/strict';
import { test } from 'node:test';
import { availableMarketQuotes, resolveFinnOverlayScope } from '../src/services/finnOverlayScope.ts';

const current = Object.freeze({ asset: 'BTC', quoteCurrency: 'USDT' });

test('undefined inherits the exact current market, explicit null removes market scope', () => {
  assert.deepEqual(resolveFinnOverlayScope(current, {}), { symbol: 'BTC', quoteCurrency: 'USDT' });
  assert.deepEqual(resolveFinnOverlayScope(current, { quoteCurrency: null }), { symbol: 'BTC', quoteCurrency: null });
  assert.deepEqual(resolveFinnOverlayScope(current, { symbol: null }), { symbol: null, quoteCurrency: null });
  assert.deepEqual(resolveFinnOverlayScope(current, { symbol: null, quoteCurrency: 'EUR' }), { symbol: null, quoteCurrency: null });
});

test('another asset cannot inherit the analysis quote and explicit pairs are preserved', () => {
  assert.deepEqual(resolveFinnOverlayScope(current, { symbol: 'ETH' }), { symbol: 'ETH', quoteCurrency: null });
  assert.deepEqual(resolveFinnOverlayScope(current, { symbol: 'ETH', quoteCurrency: 'EUR' }), { symbol: 'ETH', quoteCurrency: 'EUR' });
  assert.deepEqual(resolveFinnOverlayScope(current, { symbol: 'BTC', quoteCurrency: 'EUR' }), { symbol: 'BTC', quoteCurrency: 'EUR' });
  assert.deepEqual(current, { asset: 'BTC', quoteCurrency: 'USDT' });
});

test('known markets cannot be expanded by a stale retained quote', () => {
  assert.deepEqual(availableMarketQuotes(['EUR'], 'USDT'), ['EUR']);
  assert.deepEqual(availableMarketQuotes(['usdt', 'eur', 'EUR'], 'USD'), ['EUR', 'USDT']);
  assert.deepEqual(availableMarketQuotes([], null), []);
  assert.deepEqual(availableMarketQuotes([], 'EUR'), ['EUR']);
});
