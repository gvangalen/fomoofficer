import test from "node:test";
import assert from "node:assert/strict";
import { emptySelfAssessment, selfAssessmentDraft, selfAssessmentProgress, selfAssessmentDirty } from "../lib/cfoSelfAssessmentPresentation.mjs";

test("new execution has four independent unreviewed fields", () => {
  const first = emptySelfAssessment(); const next = emptySelfAssessment();
  first.coaching.status = "FAIL"; first.coaching.note = "Own finding";
  assert.equal(next.coaching.status, null); assert.equal(next.coaching.note, "");
  assert.equal(selfAssessmentProgress(next), 0);
});
test("unknown is an explicit reviewed status and never a success", () => {
  const draft = emptySelfAssessment(); draft.presentation.status = "UNKNOWN";
  assert.equal(selfAssessmentProgress(draft), 1);
  assert.equal(selfAssessmentDraft(draft).presentation.status, "UNKNOWN");
  assert.equal(draft.understanding.status, null);
});
test("invalid data remains unreviewed and strings are never interpreted", () => {
  const draft = selfAssessmentDraft({ coaching: { status: "APPROVED", note: "<script>text</script>" } });
  assert.equal(draft.coaching.status, null); assert.equal(draft.coaching.note, "<script>text</script>");
});
test("dirty state distinguishes a judgment, note and clearing a judgment", () => {
  const saved = emptySelfAssessment(); const draft = selfAssessmentDraft(saved);
  assert.equal(selfAssessmentDirty(saved, draft), false);
  draft.sources.status = "UNKNOWN"; assert.equal(selfAssessmentDirty(saved, draft), true);
  draft.sources.status = null; draft.sources.note = "Pending evidence";
  assert.equal(selfAssessmentDirty(saved, draft), true);
});

test('own source accepts the existing technical-case reference without reconstructing content', async () => {
  const { selfAssessmentSourceRunId } = await import('../lib/cfoSelfAssessmentPresentation.mjs');
  assert.equal(selfAssessmentSourceRunId('run:own-run-123'), 'own-run-123');
  assert.equal(selfAssessmentSourceRunId(' own-run-123 '), 'own-run-123');
  for (const value of ['qa:10000000-0000-4000-8000-000000000001:A1', 'https://example.test/run/own-run-123', '../own-run-123', 'x'.repeat(129), '', null]) assert.equal(selfAssessmentSourceRunId(value), null);
});

test('one-use run handoff is owner-bound, expires and contains no conversation text', async () => {
  const { rememberSelfAssessmentRun, takeSelfAssessmentRun, clearSelfAssessmentHandoff } = await import('../lib/cfoSelfAssessmentPresentation.mjs');
  rememberSelfAssessmentRun('run:own-run-123', 10, 1000);
  assert.equal(takeSelfAssessmentRun(11, 1001), null);
  assert.equal(takeSelfAssessmentRun(10, 1002), null);
  rememberSelfAssessmentRun('own-run-123', 10, 1000);
  assert.equal(takeSelfAssessmentRun(10, 1001), 'own-run-123');
  assert.equal(takeSelfAssessmentRun(10, 1002), null);
  rememberSelfAssessmentRun('own-run-123', 10, 1000);
  assert.equal(takeSelfAssessmentRun(10, 301001), null);
  rememberSelfAssessmentRun('own-run-123', 10, 1000); clearSelfAssessmentHandoff();
  assert.equal(takeSelfAssessmentRun(10, 1001), null);
});
