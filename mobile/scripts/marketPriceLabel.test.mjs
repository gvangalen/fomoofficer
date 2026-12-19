import assert from 'node:assert/strict';
import { test } from 'node:test';
import { marketPriceLabel } from '../src/services/marketPriceLabel.ts';
test('EUR, USD and USDT labels cannot be substituted for each other', () => {
  assert.match(marketPriceLabel(67500, 'EUR', 'nl-NL'), /€/);
  assert.doesNotMatch(marketPriceLabel(67500, 'EUR', 'nl-NL'), /\$/);
  assert.match(marketPriceLabel(67500, 'USD', 'en-US'), /\$/);
  assert.match(marketPriceLabel(67500, 'USDT', 'nl-NL'), / USDT$/);
  assert.doesNotMatch(marketPriceLabel(67500, 'USDT', 'nl-NL'), /[€$]/);
});
test('an absent value or unknown quote cannot become a price', () => {
  for (const n of [undefined, null, NaN, Infinity]) assert.equal(marketPriceLabel(n, 'EUR', 'nl-NL'), '—');
  assert.equal(marketPriceLabel(67500, null, 'nl-NL'), '—');
  assert.equal(marketPriceLabel(0, 'EUR', 'nl-NL').includes('0'), true);
});
