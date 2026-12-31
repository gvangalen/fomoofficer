// Manual judgments are separate from published QA; empty is not UNKNOWN.
export const SELF_ASSESSMENT_STAGES = Object.freeze(["understanding", "sources", "coaching", "presentation"]);
export const SELF_ASSESSMENT_STATUSES = Object.freeze(["PASS", "FAIL", "UNKNOWN", "NOT_APPLICABLE"]);

export function emptySelfAssessment() {
  return Object.fromEntries(SELF_ASSESSMENT_STAGES.map((stage) => [stage, { status: null, note: "" }]));
}

export function selfAssessmentDraft(value) {
  const empty = emptySelfAssessment();
  if (!value || typeof value !== "object") return empty;
  return Object.fromEntries(SELF_ASSESSMENT_STAGES.map((stage) => {
    const step = value[stage];
    return [stage, {
      status: SELF_ASSESSMENT_STATUSES.includes(step?.status) ? step.status : null,
      note: typeof step?.note === "string" ? step.note : "",
    }];
  }));
}

export function selfAssessmentProgress(value) {
  const draft = selfAssessmentDraft(value);
  return SELF_ASSESSMENT_STAGES.filter((stage) => draft[stage].status !== null).length;
}

export function selfAssessmentDirty(saved, draft) {
  return JSON.stringify(selfAssessmentDraft(saved)) !== JSON.stringify(selfAssessmentDraft(draft));
}

// A technical-case reference is only an identifier, never question/answer text.
export function selfAssessmentSourceRunId(value) {
  if (typeof value !== 'string') return null;
  const raw = value.trim();
  const id = raw.startsWith('run:') ? raw.slice(4) : raw;
  return /^[A-Za-z0-9_-]{8,128}$/.test(id) ? id : null;
}

let pendingOwnTest = null;
export function clearSelfAssessmentHandoff() { pendingOwnTest = null; }
export function rememberSelfAssessmentRun(reference, ownerId, now = Date.now()) {
  const runId = selfAssessmentSourceRunId(reference);
  const owner = Number(ownerId);
  pendingOwnTest = runId && Number.isSafeInteger(owner) && owner > 0 && Number.isFinite(now)
    ? { runId, owner, created: now } : null;
}
export function takeSelfAssessmentRun(ownerId, now = Date.now()) {
  const pending = pendingOwnTest; pendingOwnTest = null;
  if (!pending || pending.owner !== Number(ownerId) || !Number.isFinite(now)
      || now < pending.created || now - pending.created > 300000) return null;
  return pending.runId;
}
