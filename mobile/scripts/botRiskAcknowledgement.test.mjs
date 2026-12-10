import assert from 'node:assert/strict';
import { test } from 'node:test';

import { botRiskAcknowledgement, botUpdateErrorMessage } from '../src/services/botRiskAcknowledgement.ts';

test('only an exact server risk challenge can open the separate mobile confirmation', () => {
  const challenge = {
    status: 409,
    payload: { detail: {
      code: 'BOT_RISK_ACK_REQUIRED',
      message: 'Confirm the increased risk.',
      behavioral_event: { reasons: ['bot naar live trading gezet', 'daglimiet verhoogd'] },
    } },
  };
  assert.deepEqual(botRiskAcknowledgement(challenge), {
    message: 'Confirm the increased risk.',
    reasons: ['bot naar live trading gezet', 'daglimiet verhoogd'],
  });
  assert.equal(botRiskAcknowledgement({ ...challenge, status: 400 }), null);
  assert.equal(botRiskAcknowledgement({ status: 409, payload: { detail: {
    code: 'BOT_ENVIRONMENT_HISTORY_LOCKED', message: 'History preserved',
  } } }), null);
  assert.equal(botRiskAcknowledgement({ status: 409, payload: { detail: {
    code: 'BOT_RISK_ACK_REQUIRED', behavioral_event: { reasons: [] },
  } } }), null);
});

test('structured backend rejection is shown without treating it as risk consent', () => {
  const historyLocked = { status: 409, payload: { detail: {
    code: 'BOT_ENVIRONMENT_HISTORY_LOCKED',
    message: 'Maak een nieuwe bot voor een andere handelsomgeving.',
  } } };
  assert.equal(botUpdateErrorMessage(historyLocked),
    'Maak een nieuwe bot voor een andere handelsomgeving.');
  assert.equal(botRiskAcknowledgement(historyLocked), null);
});
