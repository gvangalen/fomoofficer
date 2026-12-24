import assert from 'node:assert/strict';
import { test } from 'node:test';
import { isTestAddress } from '../lib/adminTestAccounts.js';

test('only reserved email domains expose the test cleanup control', () => {
  for (const address of ['agent@tradamind.example', 'agent@sub.invalid', 'one@test', 'UPPER@EXAMPLE']) {
    assert.equal(isTestAddress(address), true, address);
  }
  for (const address of ['qa-real@hotmail.com', 'someone@example.com', 'name@invalid.org', 'name@test.com', null, '']) {
    assert.equal(isTestAddress(address), false, String(address));
  }
});
