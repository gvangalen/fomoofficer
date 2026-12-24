// Display only. The API independently enforces every deletion boundary.
export function isTestAddress(email) {
  return /@(?:[^@]+\.)?(?:example|invalid|test)$/i.test(String(email || ""));
}
