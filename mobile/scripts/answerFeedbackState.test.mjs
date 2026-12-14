import assert from 'node:assert/strict';
import test from 'node:test';
import { completedAnswerRunId, shouldRemoveAnswerFeedback } from '../src/services/answerFeedbackState.ts';

test('only completed answers with a run ID can be rated', () => {
  assert.equal(completedAnswerRunId({ status: 'complete', run_id: 'finn-v2-run-123' }), 'finn-v2-run-123');
  assert.equal(completedAnswerRunId({ status: 'collecting', run_id: 'finn-v2-run-123' }), undefined);
  assert.equal(completedAnswerRunId({ status: 'complete', run_id: ' ' }), undefined);
});

test('a repeated thumbs-down removes the rating even after a reason was saved', () => {
  assert.equal(shouldRemoveAnswerFeedback('down', 'down', null), true);
  assert.equal(shouldRemoveAnswerFeedback('down', 'down', 'wrong_facts'), false);
  assert.equal(shouldRemoveAnswerFeedback('down', 'up', null), false);
});
