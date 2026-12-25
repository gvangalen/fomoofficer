const CONSENT_PATH = "/api/assistant/v2/live-diagnostic/consent";
const DENIAL_REASONS = new Set([
  "SESSION_UNAVAILABLE",
  "CAPTURE_INACTIVE",
  "CAPTURE_CONFIG_UNAVAILABLE",
  "OWNER_NOT_ELIGIBLE",
  "OWNER_CLAIMS_UNAVAILABLE",
  "OWNER_ACCOUNT_UNAVAILABLE",
  "OWNER_TEST_DOMAIN_UNAVAILABLE",
  "OWNER_RESERVED",
]);

export function diagnosticConsentDenial(error) {
  if (error?.status !== 403 && error?.status !== 404) return null;
  if (typeof error.body !== "string" || error.body.length > 1024) return null;
  try {
    const detail = JSON.parse(error.body)?.detail;
    if (detail?.code !== "diagnostic_consent_denied") return null;
    return DENIAL_REASONS.has(detail.reason) ? detail.reason : null;
  } catch {
    return null;
  }
}

export function suppressDiagnosticConsentRawLog(path) {
  return path === CONSENT_PATH;
}
