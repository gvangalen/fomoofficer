import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createScopedRequestGate, selectAnalysisQuote } from '../src/services/scopedRequestGate.ts';
const deferred = () => { let resolve; const promise = new Promise(done => { resolve = done; }); return { promise, resolve }; };

test('delayed BTC/EUR cannot overwrite ETH/USDT or partially normalize its quote', async () => {
  const gate = createScopedRequestGate(); let visible;
  const btc = gate.select('BTC'); const old = gate.beginRequest(btc); const pendingBtc = deferred();
  const oldLoad = pendingBtc.promise.then(data => { if (gate.accepts(old)) visible = data; });
  const eth = gate.select('ETH'); const fresh = gate.beginRequest(eth);
  assert.deepEqual(selectAnalysisQuote(['EUR'], 'USDT', false), { quotes: ['USDT'], selectedQuote: 'USDT', canPersist: false });
  const pendingEth = deferred();
  const currentLoad = pendingEth.promise.then(data => { if (gate.accepts(fresh)) visible = data; });
  pendingEth.resolve({ symbol: 'ETH', quotes: ['USDT'], price: 2500 }); await currentLoad;
  pendingBtc.resolve({ symbol: 'BTC', quotes: ['EUR'], price: 80000 }); await oldLoad;
  assert.deepEqual(visible, { symbol: 'ETH', quotes: ['USDT'], price: 2500 });
  assert.equal(selectAnalysisQuote(visible.quotes, 'USDT', true).selectedQuote, 'USDT');
});

test('A to B to A rejects the first A response', () => {
  const gate = createScopedRequestGate(); const original = gate.select('BTC/EUR'); const old = gate.beginRequest(original);
  gate.select('ETH/USDT'); const latest = gate.select('BTC/EUR'); const fresh = gate.beginRequest(latest);
  assert.equal(gate.accepts(old), false); assert.equal(gate.accepts(fresh), true);
});

test('overlapping refreshes on the same pair only accept the newest response', async () => {
  const gate = createScopedRequestGate(); const selected = gate.select('ETH/USDT');
  const first = gate.beginRequest(selected); const a = deferred(); let visible;
  const oldLoad = a.promise.then(value => { if (gate.accepts(first)) visible = value; });
  const second = gate.beginRequest(selected); const b = deferred();
  const newLoad = b.promise.then(value => { if (gate.accepts(second)) visible = value; });
  b.resolve(2501); await newLoad; a.resolve(2400); await oldLoad;
  assert.equal(visible, 2501); assert.equal(gate.accepts(first), false);
});

test('only complete lists correct an unsupported retained quote', () => {
  assert.equal(selectAnalysisQuote(['EUR'], 'USDT', false).selectedQuote, 'USDT');
  assert.deepEqual(selectAnalysisQuote(['EUR'], 'USDT', true), { quotes: ['EUR'], selectedQuote: 'EUR', canPersist: true });
  assert.deepEqual(selectAnalysisQuote(['EUR', 'USDT'], 'USDT', true).quotes, ['EUR', 'USDT']);
});


test('retiring a mounted selection rejects late failures even after strict-mode reactivation', () => {
  const gate = createScopedRequestGate(); const selection = { key: 'ETH/USDT' };
  gate.activate(selection); const old = gate.beginRequest(selection);
  gate.retire(selection); gate.activate(selection);
  assert.equal(gate.accepts(old), false);
  const fresh = gate.beginRequest(selection);
  assert.equal(gate.accepts(fresh), true);
});
