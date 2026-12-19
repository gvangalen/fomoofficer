import assert from 'node:assert/strict';
import { test } from 'node:test';
import { automationBotDecision } from '../src/services/automationBotDecision.ts';
test('today decision binds bot id and exact symbol, never the first asset decision', () => {
  const rows=[{bot_id:1,symbol:'BTC',quote_currency:'EUR',action:'buy'},{bot_id:2,symbol:'ETH',quote_currency:'EUR',action:'hold'},{bot_id:3,symbol:'BTC',quote_currency:'EUR',action:'sell'}];
  assert.equal(automationBotDecision(rows,3,'BTC','EUR'),rows[2]);
  assert.equal(automationBotDecision(rows,2,'BTC','EUR'),undefined);
  assert.equal(automationBotDecision(rows,99,'BTC','EUR'),undefined);
  assert.equal(automationBotDecision(undefined,1,'BTC',null),undefined);
});
test('a conflicting verified quote cannot be presented for this bot pair', () => {
  const row={bot_id:1,symbol:'BTC',market_quote_source_ref:{quote_currency:'USDT'}};
  assert.equal(automationBotDecision([row],1,'BTC','EUR'),undefined);
  assert.equal(automationBotDecision([row],1,'BTC','USDT'),row);
});

test('missing or malformed exact-pair identity stays unavailable', () => {
  assert.equal(automationBotDecision([{bot_id:1,symbol:'BTC'}],1,'BTC','EUR'),undefined);
  assert.equal(automationBotDecision([{bot_id:true,symbol:'BTC',quote_currency:'EUR'}],1,'BTC','EUR'),undefined);
  assert.equal(automationBotDecision([{bot_id:1,symbol:'BTC',quote_currency:'EUR'}],1,'BTC',null),undefined);
});

test('conflicting decision provenance is never used', () => {
  assert.equal(automationBotDecision([{bot_id:1,symbol:'BTC',quote_currency:'EUR',market_quote_source_ref:{quote_currency:'USDT'}}],1,'BTC','EUR'),undefined);
});
