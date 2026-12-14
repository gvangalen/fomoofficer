export type AnswerFeedbackReason = 'wrong_facts' | 'too_generic' | 'unclear' | 'not_relevant';

export function completedAnswerRunId(state: { status?: string; run_id?: string } | null | undefined) {
  return state?.status === 'complete' && typeof state.run_id === 'string' && state.run_id.trim()
    ? state.run_id : undefined;
}

export function shouldRemoveAnswerFeedback(currentRating: 'up' | 'down' | null | undefined,
  nextRating: 'up' | 'down', reason: AnswerFeedbackReason | null) {
  return currentRating === nextRating && reason === null;
}
