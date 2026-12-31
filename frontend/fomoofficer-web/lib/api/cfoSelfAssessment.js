import { fetchAuth } from '@/lib/api/auth';
const base = '/api/admin/cfo-quality/self-assessment';
const caseRef = (id) => {
  if (!/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/i.test(id)) throw new Error('invalid_self_assessment_case');
  return `${base}/cases/${encodeURIComponent(id)}`;
};
export const fetchOwnAssessmentCases = ({ signal, offset = 0 } = {}) => fetchAuth(`${base}/cases?limit=20&offset=${Number.isInteger(offset) && offset >= 0 ? offset : 0}`, { method: 'GET', cache: 'no-store', signal });
export const designateAssessmentCase = (body) => fetchAuth(`${base}/cases`, { method: 'POST', body: JSON.stringify(body), cache: 'no-store' });
export const fetchOwnAssessmentCase = (id, { signal } = {}) => fetchAuth(caseRef(id), { method: 'GET', cache: 'no-store', signal });
export const saveOwnAssessment = (id, body) => fetchAuth(`${caseRef(id)}/reviews`, { method: 'POST', body: JSON.stringify(body), cache: 'no-store' });
export const withdrawOwnAssessment = (id) => fetchAuth(caseRef(id), { method: 'DELETE', cache: 'no-store' });
