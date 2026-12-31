import assert from 'node:assert/strict';
import test from 'node:test';

import { receiptOnLayout, planChoicesFromRun, pollFinnRun, proposalActionFromRun } from '../src/services/finnRunPolling.ts';

test('only a completed, confirmable V2 run exposes its owner-bound proposal', () => {
  const response = { proposal_id: 'proposal-123', confirmation_required: true, mode: 'action' };
  assert.deepEqual(proposalActionFromRun({ run_id: 'run-1', status: 'completed', response }), {
    type: 'v2_proposal', proposal_id: 'proposal-123', requires_confirmation: true, mode: 'action',
  });
  assert.equal(proposalActionFromRun({ run_id: 'run-1', status: 'running', response }), null);
  assert.equal(proposalActionFromRun({ run_id: 'run-1', status: 'completed', response: {
    ...response, confirmation_required: false,
  } }), null);
});

test('processing turns are read until their owner-scoped run completes', async () => {
  const statuses = ['created', 'running', 'completed'];
  const result = await pollFinnRun('run-1', async (id) => ({
    run_id: id,
    status: statuses.shift(),
    response: { content: 'Geen updates voor je plan.' },
  }), undefined, 3, 0);
  assert.equal(result.status, 'completed');
  assert.equal(result.response.content, 'Geen updates voor je plan.');
});

test('a run-id mismatch cannot become another conversation answer', async () => {
  await assert.rejects(
    pollFinnRun('run-1', async () => ({ run_id: 'run-2', status: 'completed' }), undefined, 1, 0),
    /Dit gesprek kon niet veilig worden vervolgd/,
  );
});

test('an unresolved run ends with a retryable error', async () => {
  await assert.rejects(
    pollFinnRun('run-1', async (id) => ({ run_id: id, status: 'running' }), undefined, 2, 0),
    /niet afronden/,
  );
});

test('temporary polling transport failures are retried without resubmitting chat', async () => {
  let reads = 0;
  const run = await pollFinnRun('run-1', async (id) => {
    reads += 1;
    if (reads === 1) throw Object.assign(new Error('temporary gateway error'), { status: 503 });
    return { run_id: id, status: 'completed', response: { content: 'Klaar.' } };
  }, undefined, 2, 0);
  assert.equal(reads, 2);
  assert.equal(run.response.content, 'Klaar.');
});

test('stopping a run interrupts the polling delay', async () => {
  const controller = new AbortController();
  const pending = pollFinnRun('run-1', async (id) => ({ run_id: id, status: 'running' }), controller.signal, 4, 1000);
  controller.abort();
  await assert.rejects(pending, /canceled/);
});

test('a read-only choice has no proposal action and requires the completed run', () => {
  const plan_choices = ['Day', 'Swing'].map((label, index) => ({ key: String(index).repeat(64), label }));
  const run = { run_id: 'current', status: 'completed', response: { mode: 'READ', plan_choices } };
  assert.deepEqual(planChoicesFromRun(run), plan_choices);
  const partial = { ...run, response: { ...run.response, plan_choices: [plan_choices[0]] } };
  assert.deepEqual(planChoicesFromRun(partial), [plan_choices[0]]);
  assert.equal(proposalActionFromRun(partial), null);
  assert.equal(proposalActionFromRun(run), null);
  assert.equal(planChoicesFromRun({ ...run, status: 'running' }), undefined);
  for (const change of [{ mode: 'PROPOSE' }, { proposal_id: 'pending' },
    { confirmation_required: true }, { plan_choices: [] }]) {
    assert.equal(planChoicesFromRun({ ...run, response: { ...run.response, ...change } }), undefined);
  }
});

test('fresh mounted replies and clarifications can report once, stale or absent layouts cannot', () => {
  const calls = [];
  const send = async (data) => calls.push(data);
  const completed_at = '2026-12-29T11:33:34.446182Z';
  for (const status of ['completed','clarification_required']) {
    const run = {run_id:'r1', completed_at, status, response:{content:'PRIVATE'}};
    const layout = receiptOnLayout(run,'r1',send);
    const count = calls.length;
    layout('earlier','PRIVATE');
    layout('r1',undefined);
    assert.equal(calls.length,count);
    layout('r1',status === 'completed' ? 'PRIVATE' : 'different');
    layout('r1','duplicate');
    assert.equal(calls.length,count+1);
    assert.deepEqual(calls.at(-1),{surface:'mobile',completed_at,equal:status==='completed'});
    assert.equal(receiptOnLayout(run,'outdated',send), undefined);
    assert.equal(receiptOnLayout({...run,status:'processing'},'r1',send),undefined);
    assert.equal(receiptOnLayout({...run,completed_at:null},'r1',send),undefined);
  }
});
