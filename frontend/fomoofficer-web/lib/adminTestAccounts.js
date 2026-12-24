// Display only. The API independently enforces every deletion boundary.
export function isTestAddress(email) {
  return /@(?:[^@]+\.)?(?:example|invalid|test)$/i.test(String(email || ""));
}

export const MAX_TEST_ACCOUNT_SELECTION = 50;

// Selection is only a display affordance; DELETE rechecks all server guards.
export function isSelectableTestAccount(user) {
  return Number.isSafeInteger(user?.id) && user.id > 0 && user.role === 'user'
    && user.is_active === false && isTestAddress(user.email);
}

export function snapshotTestAccountSelection(users) {
  if (!Array.isArray(users) || users.length < 1 || users.length > MAX_TEST_ACCOUNT_SELECTION
    || users.some((user) => !isSelectableTestAccount(user))
    || new Set(users.map((user) => user.id)).size !== users.length) {
    throw new Error('Invalid test-account selection');
  }
  return Object.freeze(users.map(({ id, email }) => Object.freeze({ id, email })));
}

/** Each DELETE remains independently committed and authorized; never retry implicitly. */
export async function deleteTestAccountSelection(targets, deleteOne, onProgress = () => {}, shouldContinue = () => true) {
  // Validate the captured identity list before sending anything.
  const selection = snapshotTestAccountSelection(targets.map((target) => ({
    ...target, role: 'user', is_active: false,
  })));
  const results = [];
  let stopped = false;
  for (const target of selection) {
    if (stopped || !shouldContinue()) {
      results.push({ ...target, outcome: 'not_attempted' });
      continue;
    }
    try {
      const response = await deleteOne(target.id, target.email);
      if (response?.id !== target.id || response.deleted !== true) {
        results.push({ ...target, outcome: 'unconfirmed' });
        stopped = true;
        onProgress(results.length);
        continue;
      }
      results.push({ ...target, outcome: 'deleted' });
    } catch (error) {
      let code;
      try { code = JSON.parse(error.body)?.detail?.code; } catch { /* No server detail. */ }
      results.push({ ...target, outcome: 'unconfirmed', code, status: error.status });
      // Only a definitive per-account rejection permits proceeding to the next account.
      // Network/5xx failures can be ambiguous: stop and ask the operator to refresh.
      stopped = ![404, 409].includes(error.status);
    }
    onProgress(results.length);
  }
  return results;
}
