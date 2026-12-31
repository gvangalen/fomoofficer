// Acknowledgement is local and one-shot. Replayed history has no fresh mount callback.
export function receiptOnLayout(run: FinnRunEnvelope, requested: string,
  report: (fields: { surface: 'mobile'; equal: boolean; completed_at: string }) => Promise<unknown>) {
  const stamp = run.completed_at;
  const original = run.response?.content;
  if (!requested || run.run_id !== requested || !stamp || !original?.trim()
      || !['completed', 'clarification_required'].includes(run.status)) return undefined;
  let sent = false;
  return (id?: string, value?: string) => {
    if (sent || id !== requested || typeof value !== 'string') return;
    sent = true;
    try {
      void report({surface: 'mobile', equal: value === original, completed_at: stamp}).catch(() => {});
    } catch { /* Missing evidence does not block the response. */ }
  };
}

export type FinnRunEnvelope = {
  completed_at?: string | null;
  run_id: string;
  conversation_id?: string | null;
  status: string;
  mode?: string | null;
  error_code?: string | null;
  response?: {
    content?: string | null;
    plan_choices?: import('../types/assistant').PlanChoice[];
    mode?: string | null;
    proposal_id?: string | null;
    confirmation_required?: boolean;
    next_step?: { title?: string; instruction?: string } | null;
  } | null;
};

export function planChoicesFromRun(run: FinnRunEnvelope) {
  const response = run.response;
  if (run.status !== 'completed' || response?.mode !== 'READ' || response.proposal_id
    || response.confirmation_required || !Array.isArray(response.plan_choices)
    || response.plan_choices.length === 0) return undefined;
  return response.plan_choices;
}

export function proposalActionFromRun(run: FinnRunEnvelope) {
  const proposalId = run.response?.proposal_id;
  if (run.status !== 'completed' || !proposalId || !run.response?.confirmation_required) return null;
  return {
    type: 'v2_proposal' as const,
    proposal_id: proposalId,
    requires_confirmation: true,
    mode: run.response.mode || undefined,
  };
}

const TERMINAL = new Set([
  'completed', 'blocked', 'failed', 'canceled', 'unavailable',
  'downgraded', 'rejected', 'clarification_required',
]);

export async function pollFinnRun(
  runId: string,
  readRun: (runId: string) => Promise<FinnRunEnvelope>,
  signal?: AbortSignal,
  maxAttempts = 45,
  delayMs = 1500,
): Promise<FinnRunEnvelope> {
  const deadlineAt = Date.now() + 90000;
  let transientFailures = 0;
  for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
    if (signal?.aborted) throw new Error('Request canceled');
    if (Date.now() >= deadlineAt) break;
    try {
      const run = await readRun(runId);
      if (run.run_id !== runId) throw new Error('Dit gesprek kon niet veilig worden vervolgd. Start een nieuw gesprek.');
      transientFailures = 0;
      if (TERMINAL.has(run.status.toLowerCase())) return run;
    } catch (error) {
      const status = (error as { status?: number })?.status;
      if (signal?.aborted || ![0, 502, 503, 504].includes(status ?? -1) || ++transientFailures > 3) throw error;
    }
    if (attempt + 1 < maxAttempts) {
      await new Promise<void>((resolve, reject) => {
        const timer = setTimeout(() => {
          signal?.removeEventListener('abort', onAbort);
          resolve();
        }, delayMs);
        const onAbort = () => {
          clearTimeout(timer);
          reject(new Error('Request canceled'));
        };
        signal?.addEventListener('abort', onAbort, { once: true });
        if (signal?.aborted) onAbort();
      });
    }
  }
  throw new Error('CFO kon dit antwoord niet afronden. Probeer het opnieuw.');
}
