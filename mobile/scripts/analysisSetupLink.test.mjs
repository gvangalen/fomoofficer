import assert from 'node:assert/strict';
import { test } from 'node:test';
import { analysisSetupId } from '../src/services/analysisSetupLink.ts';
const exact = { symbol: 'BTC', market_id: 3, quote_currency: 'USDT' };
const workspace = matches => ({ ...exact, setup_matches: matches });
const match = (setup_id, status = 'matches') => ({ setup_id, status });

test('opens the backend-ranked setup, not another setup for the same asset', () => {
  assert.equal(analysisSetupId(workspace([match(42), match(17)]), exact), 42);
  assert.equal(analysisSetupId(workspace([match(17, 'outside_conditions')]), exact), 17);
});
test('symbol-only status never opens a higher-ranked exact-pair setup', () => {
  assert.equal(analysisSetupId([
    { ...match(99), symbol: 'BTC', market_id: 3 },
    { ...match(17), symbol: 'BTC', market_id: null },
    { ...match(42), symbol: 'BTC', market_id: null },
  ], { symbol: 'BTC' }), 17);
  assert.equal(analysisSetupId([{ ...match(99), symbol: 'BTC', market_id: 3 }], { symbol: 'BTC' }), null);
});
test('exact pair and market ID must match the tapped row', () => {
  for (const changed of [{ symbol: 'ETH' }, { quote_currency: 'EUR' }, { market_id: 4 }]) {
    assert.equal(analysisSetupId({ ...workspace([match(42)]), ...changed }, exact), null);
  }
  assert.equal(analysisSetupId([{ ...match(99), symbol: 'BTC' }], exact), null);
});
test('never guesses another target for missing, unavailable or invalid primary matches', () => {
  for (const source of [null, {}, [], workspace([]), workspace([match(1, 'unverified')]),
    workspace([match(null), match(17)]),
    ...[true, '42', 0, -1, 1.5, NaN].map(id => workspace([match(id)])),
  ]) assert.equal(analysisSetupId(source, exact), null);
});
