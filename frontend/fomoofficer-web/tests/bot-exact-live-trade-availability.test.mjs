import assert from "node:assert/strict";
import test from "node:test";

import { canOfferExactLiveTrade, canOpenBotTradePanel } from "../lib/bot/exactLiveTradeAvailability.mjs";

const bot = {
  is_live: true, is_active: true, is_paused: false,
  market_active: true, market_id: 44, strategy_market_id: 44,
  setup_market_id: 44, symbol: "BTC", market_asset_symbol: "BTC",
  quote_currency: "EUR",
};
const decision = {
  id: 8, assessment_only: true, decision_kind: "live_manual_assessment",
  order_not_created: true, decision_stale: false,
  status: "planned", action: "buy",
};

test("only an active exact BTC/EUR buy or sell assessment exposes a separate trade", () => {
  assert.equal(canOfferExactLiveTrade(bot, decision), true);
  assert.equal(canOpenBotTradePanel(bot, decision), true);
  assert.equal(canOfferExactLiveTrade(bot, { ...decision, action: "sell" }), true);
  for (const changed of [
    { is_active: false }, { is_paused: true }, { status: "paused" },
    { market_active: false }, { strategy_market_id: 45 },
    { setup_market_id: 45 }, { symbol: "ETH", market_asset_symbol: "ETH" },
    { quote_currency: "USDT" },
  ]) {
    assert.equal(canOfferExactLiveTrade({ ...bot, ...changed }, decision), false);
  }
  for (const changed of [
    { action: "hold" }, { decision_stale: true }, { status: "executed" },
    { decision_kind: "assessment" }, { order_not_created: false }, { id: null },
  ]) {
    assert.equal(canOfferExactLiveTrade(bot, { ...decision, ...changed }), false);
    assert.equal(canOpenBotTradePanel(bot, { ...decision, ...changed }), false);
  }
});

test("legacy Paper trading entry point stays available", () => {
  assert.equal(canOpenBotTradePanel({ is_live: false }, { assessment_only: false }), true);
});
