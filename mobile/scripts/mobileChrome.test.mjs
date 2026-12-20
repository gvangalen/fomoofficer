import test from 'node:test';
import assert from 'node:assert/strict';
import { mobileChromeLayout } from '../src/services/mobileChrome.ts';
import { resourceStatusText } from '../src/services/resourceStatus.ts';

test('last content clears both visible overlays on flat and notched devices', () => {
  for (const safeBottom of [0, 12, 21, 34, 48]) {
    const layout = mobileChromeLayout(safeBottom);
    assert.ok(layout.tabBottom >= safeBottom);
    assert.ok(layout.composerBottom >= layout.tabBottom + layout.tabHeight);
    assert.ok(layout.contentBottom >= layout.composerBottom + layout.composerHeight + 12);
    assert.ok(layout.contentBottom < 250, 'no screen-specific 320/340px blank tail');
  }
});
test('keyboard removes hidden chrome reserve without a negative inset', () => {
  for (const safeBottom of [0, 34]) {
    assert.ok(mobileChromeLayout(safeBottom, true).contentBottom >= 0);
    assert.ok(mobileChromeLayout(safeBottom, true).contentBottom < mobileChromeLayout(safeBottom).contentBottom);
  }
});
test('an initial timestamp cannot claim successful retrieval before a read', () => {
  for (const language of ['nl', 'en', 'de']) {
    for (const state of [{ loading: true }, { failed: true }, {}]) {
      assert.equal(resourceStatusText({ ...state, updatedAt: '09:42' }, language).includes('09:42'), false);
    }
    assert.ok(resourceStatusText({ received: true, updatedAt: '09:42' }, language).includes('09:42'));
  }
});
test('a failed refresh never presents prior data as current success', () => {
  assert.match(resourceStatusText({ failed: true, received: true, updatedAt: '09:42' }, 'nl'), /eerder opgehaalde/);
  assert.equal(resourceStatusText({ refreshing: true, received: true, updatedAt: '09:42' }, 'nl'), 'Gegevens vernieuwen…');
});
