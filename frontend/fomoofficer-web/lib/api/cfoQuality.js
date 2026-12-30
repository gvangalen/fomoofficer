import { fetchAuth } from '@/lib/api/auth';
import { qualityCaseRef, qualityQuery } from '@/lib/cfoQualityPresentation.mjs';

export function fetchCfoQualityOverview(filters, { signal } = {}) {
  return fetchAuth(`/api/admin/cfo-quality/overview?${qualityQuery(filters)}`, { method: 'GET', signal });
}

export function fetchCfoQualityCases(filters, { signal } = {}) {
  return fetchAuth(`/api/admin/cfo-quality/cases?${qualityQuery(filters)}`, { method: 'GET', signal });
}

export function fetchCfoQualityCase(caseId, { signal } = {}) {
  if (!qualityCaseRef(caseId)) return Promise.reject(new Error('invalid_quality_case'));
  return fetchAuth(`/api/admin/cfo-quality/cases/${encodeURIComponent(caseId)}`, { method: 'GET', signal });
}
