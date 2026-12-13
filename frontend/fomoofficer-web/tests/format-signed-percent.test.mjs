import test from "node:test";
import assert from "node:assert/strict";

import { formatSignedPercent } from "../lib/workspace/formatSignedPercent.mjs";

test("Dutch active asset and watchlist changes use a decimal comma", () => {
  assert.equal(formatSignedPercent(0.01, "nl"), "+0,01%");
  assert.equal(formatSignedPercent(-0.01, "nl"), "-0,01%");
});

test("other locales and missing changes stay readable", () => {
  assert.equal(formatSignedPercent(0.01, "en"), "+0.01%");
  assert.equal(formatSignedPercent(null, "nl"), "—");
});
