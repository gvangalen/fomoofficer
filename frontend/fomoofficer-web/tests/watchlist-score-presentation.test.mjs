import test from "node:test";
import assert from "node:assert/strict";

import { isActiveWatchlistRow, watchlistScorePresentation } from "../lib/workspace/watchlistScorePresentation.mjs";

test("active score belongs only to the exact quoted market", () => {
  const active = { symbol: "BTC", quoteCurrency: "USDT", marketId: 7 };
  assert.equal(isActiveWatchlistRow({ symbol: "BTC", quoteCurrency: "USDT", marketId: 7 }, active), true);
  assert.equal(isActiveWatchlistRow({ symbol: "BTC", quoteCurrency: "EUR", marketId: 7 }, active), false);
  assert.equal(isActiveWatchlistRow({ symbol: "BTC" }, active), false);
  assert.equal(isActiveWatchlistRow({ symbol: "BTC", quoteCurrency: "USDT", marketId: 8 }, active), false);
});

test("active watchlist row uses the current verified daily benchmark", () => {
  assert.deepEqual(watchlistScorePresentation({
    rowScore: null, active: true, activeWorkspaceReady: true,
    activeScore: 30.7, isDailyBenchmark: true,
  }), { score: 30.7, basis: "daily" });
});

test("active watchlist row names a selected period score instead of calling it a daily benchmark", () => {
  assert.deepEqual(watchlistScorePresentation({
    rowScore: null, active: true, activeWorkspaceReady: true,
    activeScore: 24, isDailyBenchmark: false,
  }), { score: 24, basis: "selected_period" });
});

test("partial score stays explicitly indicative and is never substituted for a verified score", () => {
  assert.deepEqual(watchlistScorePresentation({
    rowScore: null, active: true, activeWorkspaceReady: true,
    activeScore: null, indicativeScore: 30.7, isDailyBenchmark: true,
  }), { score: 30.7, basis: "indicative" });
  assert.deepEqual(watchlistScorePresentation({
    rowScore: null, active: true, activeWorkspaceReady: true,
    activeScore: null, indicativeScore: 30.7, isDailyBenchmark: false,
  }), { score: null, basis: "unavailable" });
});

test("another pair keeps its own daily score and never borrows the active score", () => {
  assert.deepEqual(watchlistScorePresentation({
    rowScore: 41, active: false, activeWorkspaceReady: true,
    activeScore: 24, indicativeScore: 30.7, isDailyBenchmark: false,
  }), { score: 41, basis: "daily" });
});

test("a valid daily row score remains visible when the selected period has no score", () => {
  assert.deepEqual(watchlistScorePresentation({
    rowScore: 41, active: true, activeWorkspaceReady: true,
    activeScore: null, isDailyBenchmark: false,
  }), { score: 41, basis: "daily" });
});
