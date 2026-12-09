import assert from "node:assert/strict";
import test from "node:test";

import { canConfirmManualOrder, isManualOrderExecutionBlocked } from "../lib/bot/manualOrderReadiness.mjs";

test("a verified read-only exact-market preflight cannot offer Live order confirmation", () => {
  const checkedButExecutionPending = {
    ok: false, blocked: true, code: "EXACT_MARKET_EXECUTION_PENDING",
    mode: "manual_order_preflight", is_live: true,
    verified: { manual_order_preflight: true, no_exchange_order: true },
    live_market_price: { source: "verified_bitvavo_eur_ticker", exchange_pair: "BTC/EUR" },
  };
  assert.equal(isManualOrderExecutionBlocked(checkedButExecutionPending), true);
  assert.equal(canConfirmManualOrder(checkedButExecutionPending, true, false), false);
  assert.equal(canConfirmManualOrder({ ...checkedButExecutionPending, ok: true, blocked: false }, true, false), false);
  assert.equal(canConfirmManualOrder({ is_live: true, blocked: false }, true, false), false);
});

test("confirmation requires a clear result and separate Live acknowledgement", () => {
  assert.equal(canConfirmManualOrder({ ok: true, blocked: false, is_live: true }, false, false), false);
  assert.equal(canConfirmManualOrder({ ok: true, blocked: false, is_live: true }, true, false), true);
  assert.equal(canConfirmManualOrder({ ok: true, blocked: false, is_live: true }, true, true), false);
  assert.equal(canConfirmManualOrder({ ok: true, blocked: false, is_live: false }, false, false), true);
});
