import { fetchAuth } from '@/lib/api/auth';

/**
 * Haalt alle AI statistieken op voor het admin dashboard.
 * Vereist rol: 'admin'
 */
export const fetchAdminAiStats = () => {
  return fetchAuth(`/api/admin/ai/stats`, {
    method: 'GET',
  });
};

/**
 * Haalt alle gebruikers op voor het admin dashboard.
 * Vereist rol: 'admin'
 */
export const fetchAdminUsers = ({ offset = 0, limit = 50, search = '', plan = 'all', accountView = 'all' } = {}) => {
  const query = new URLSearchParams({ offset, limit, search, plan, account_view: accountView });
  return fetchAuth(`/api/admin/users/page?${query}`, {
    method: 'GET',
  });
};

export const fetchAdminUserUsage = (userId) => {
  return fetchAuth(`/api/admin/users/${encodeURIComponent(userId)}/usage`, { method: 'GET' });
};

export const fetchAdminFinnV2Overview = () => {
  return fetchAuth('/api/admin/finn-v2/overview', { method: 'GET' });
};

/** Role changes require a separate confirmation and must never be replayed automatically. */
export async function changeAdminUserRole(target, actorId, nextRole, confirmation) {
  const result = await fetchAuth(`/api/admin/users/${encodeURIComponent(target.id)}/role`, {
    method: 'PATCH',
    body: JSON.stringify({
      actor_id: actorId, expected_role: target.role, role: nextRole, confirm_email: confirmation,
    }),
    _retry: true,
    _csrfRetry: true,
    signal: AbortSignal.timeout(30000),
  });
  if (result?.id !== target.id || result.role !== nextRole ||
      (nextRole === 'admin' && result.email_verified !== true)) {
    throw new Error('Unconfirmed role change');
  }
  return result;
}

/** Update een gebruiker (plan, limiet, status) door een admin. */
export const updateAdminUser = (userId, updates) => {
  return fetchAuth(`/api/admin/users/${userId}`, {
    method: 'PATCH',
    body: JSON.stringify(updates)
  });
};

/**
 * Haalt systeemlogs op met filters.
 */
export const fetchAdminLogs = (filters = {}, options = {}) => {
  const query = new URLSearchParams(filters).toString();
  return fetchAuth(`/api/admin/logs?${query}`, {
    method: 'GET',
    ...options,
  });
};

/**
 * Analyseert recente logs met AI.
 */
export const analyzeAdminLogs = () => {
  return fetchAuth(`/api/admin/logs/analyze`, {
    method: 'POST',
  });
};

export const fetchSystemHealth = () => {
  return fetchAuth(`/api/system/health`, {
    method: 'GET',
  });
};

export const fetchFinnAnalytics = () => {
  return fetchAuth(`/api/system/finn-analytics`, {
    method: 'GET',
  });
};

export const fetchOpenAiRuntime = () => {
  return fetchAuth(`/api/system/openai-runtime`, {
    method: 'GET',
  });
};

export const fetchAdminTelemetry = async () => {
  const [analytics, openaiRuntime, finnV2] = await Promise.allSettled([
    fetchFinnAnalytics(),
    fetchOpenAiRuntime(),
    fetchAdminFinnV2Overview(),
  ]);
  if (analytics.status === 'rejected') throw analytics.reason;
  return {
    analytics: analytics.value,
    openaiRuntime: openaiRuntime.status === 'fulfilled' ? openaiRuntime.value : null,
    finnV2: finnV2.status === 'fulfilled' ? finnV2.value : null,
  };
};

/** Permanently delete one reviewed inactive test account after explicit confirmation. */
export const deleteAdminTestUser = async (userId, confirmEmail, { preventReplay = false } = {}) => {
  const controller = preventReplay ? new AbortController() : null;
  let timeout;
  const expired = preventReplay ? new Promise((_, reject) => {
    timeout = setTimeout(() => {
      controller.abort();
      reject(new Error('Deletion outcome unknown after timeout'));
    }, 30_000);
  }) : null;
  const request = fetchAuth(`/api/admin/users/${encodeURIComponent(userId)}`, {
    method: 'DELETE',
    body: JSON.stringify({ confirm_email: confirmEmail, acknowledge_permanent: true }),
    // A confirmed batch must stop on auth/CSRF failure, never replay a mutation.
    _retry: preventReplay,
    _csrfRetry: preventReplay,
    ...(controller ? { signal: controller.signal } : {}),
  });
  try {
    return await (expired ? Promise.race([request, expired]) : request);
  } finally {
    clearTimeout(timeout);
  }
};
