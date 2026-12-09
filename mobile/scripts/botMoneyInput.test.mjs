import assert from 'node:assert/strict';
import { test } from 'node:test';

import { formatBotMoneyInput, parseBotMoneyInput } from '../src/services/botMoneyInput.ts';

test('bot money fields preserve cents through display and save', () => {
  for (const amount of [0, 10.5, 100.49, 100.5, 1234.56]) {
    assert.equal(parseBotMoneyInput(formatBotMoneyInput(amount)), amount);
  }
  assert.equal(parseBotMoneyInput('10.50'), 10.5);
  assert.equal(parseBotMoneyInput('10,50'), 10.5);
});

test('bot money fields reject ambiguous grouping and malformed amounts', () => {
  for (const input of ['1.234', '1,234', '1.000,50', '1,000.50', '-5', '12.', 'abc']) {
    assert.equal(parseBotMoneyInput(input), null);
  }
});
