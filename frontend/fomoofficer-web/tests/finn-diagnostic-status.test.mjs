import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";
import {
  diagnosticConsentDenial,
  suppressDiagnosticConsentRawLog,
} from "../lib/finnDiagnosticStatus.js";

const reasons = [
  "SESSION_UNAVAILABLE",
  "CAPTURE_INACTIVE",
  "CAPTURE_CONFIG_UNAVAILABLE",
  "OWNER_NOT_ELIGIBLE",
];

test("only bounded, exact consent denials become visible status codes", () => {
  for (const reason of reasons) {
    for (const status of [403, 404]) {
      assert.equal(diagnosticConsentDenial({ status, body: JSON.stringify({
        detail: { code: "diagnostic_consent_denied", reason },
      }) }), reason);
    }
  }
  for (const error of [
    { status: 401, body: JSON.stringify({ detail: { code: "diagnostic_consent_denied", reason: reasons[0] } }) },
    { status: 503, body: JSON.stringify({ detail: { code: "diagnostic_consent_denied", reason: reasons[0] } }) },
    { status: 403, body: JSON.stringify({ detail: { code: "other", reason: reasons[0] } }) },
    { status: 403, body: JSON.stringify({ detail: { code: "diagnostic_consent_denied", reason: "PRIVATE_ID_7" } }) },
    { status: 403, body: "<html>private-token</html>" },
    { status: 403, body: { detail: { code: "diagnostic_consent_denied", reason: reasons[0] } } },
    { status: 403, body: "x".repeat(1025) },
    null,
  ]) {
    assert.equal(diagnosticConsentDenial(error), null);
  }
});

test("raw console body is suppressed only for this consent endpoint", async () => {
  const consent = "/api/assistant/v2/live-diagnostic/consent";
  assert.equal(suppressDiagnosticConsentRawLog(consent, 403), true);
  assert.equal(suppressDiagnosticConsentRawLog(consent, 404), true);
  assert.equal(suppressDiagnosticConsentRawLog(consent, 401), false);
  assert.equal(suppressDiagnosticConsentRawLog(consent, 503), false);
  assert.equal(suppressDiagnosticConsentRawLog("/api/assistant/v2/live-diagnostic/stop", 403), false);
  assert.equal(suppressDiagnosticConsentRawLog("/api/assistant/chat", 403), false);
  const source = await readFile(new URL("../lib/api/auth.ts", import.meta.url), "utf8");
  assert.match(source, /!suppressDiagnosticConsentRawLog\(path, res\.status\)/);
});

test("diagnostic code stays in the test-only panel and resets with owner and new start", async () => {
  const source = await readFile(new URL("../components/ui/AIAssistant.jsx", import.meta.url), "utf8");
  assert.match(source, /diagnosticLink && user\?\.id/);
  assert.match(source, /data-finn-diagnostic-denial=\{diagnosticDenialReason\}/);
  assert.match(source, /setDiagnosticDenialReason\(diagnosticConsentDenial\(error\)\)/);
  assert.match(source, /const startNewFinnConversation = async \(\) => \{\s*setDiagnosticDenialReason\(null\)/);
  assert.match(source, /setDiagnosticConsent\(null\);\s*setDiagnosticDenialReason\(null\)/);
});
