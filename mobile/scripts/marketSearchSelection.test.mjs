import assert from 'node:assert/strict';
import { test } from 'node:test';
import { selectableSearchMarkets, verifiedSearchMarketId } from '../src/services/marketSearchSelection.ts';
test('only available exact EUR/USDT crypto pairs can be selected', () => {
 const rows=[{pair:'BTC/EUR',quote_currency:'EUR',status:'available'},{pair:'BTC/USDT',quote_currency:'USDT',status:'unavailable'},{pair:'ETH/EUR',quote_currency:'EUR',status:'available'},{pair:'BTC/USD',quote_currency:'USD',status:'available'}];
 assert.deepEqual(selectableSearchMarkets('BTC',rows),[rows[0]]);
});
test('registration response must match exact symbol/quote and positive integer identity', () => {
 assert.equal(verifiedSearchMarketId('BTC','EUR',{market_id:42,pair:'BTC/EUR',quote_currency:'EUR'}),42);
 for(const row of [{market_id:0,pair:'BTC/EUR',quote_currency:'EUR'},{market_id:42,pair:'BTC/USDT',quote_currency:'USDT'},{market_id:42,pair:'ETH/EUR',quote_currency:'EUR'},{market_id:1.5,pair:'BTC/EUR',quote_currency:'EUR'}]) assert.throws(()=>verifiedSearchMarketId('BTC','EUR',row));
});
