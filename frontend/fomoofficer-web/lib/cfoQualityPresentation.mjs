/** Display only measured counts and ratios; absent evidence never becomes zero or PASS. */
export const CFO_QUALITY_STATUSES = Object.freeze(["PASS", "FAIL", "UNKNOWN", "NOT_APPLICABLE"]);
export const CFO_QUALITY_DATASETS = Object.freeze(["runtime_technical", "qa", "synthetic"]);
export const CFO_QUALITY_METHODS = Object.freeze(["all", "independent_qa", "human_review", "synthetic_test"]);

export function qualityCount(value) {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0 ? value : null;
}

export function qualityRatio(numerator, denominator) {
  const n = qualityCount(numerator), d = qualityCount(denominator);
  return n === null || d === null || d === 0 || n > d ? null : n / d;
}

export function qualityPercent(numerator, denominator, locale = "nl") {
  const value = qualityRatio(numerator, denominator);
  return value === null ? null : new Intl.NumberFormat(locale, { style: "percent", maximumFractionDigits: 1 }).format(value);
}

export function qualityStatus(value) {
  return CFO_QUALITY_STATUSES.includes(value) ? value : "UNKNOWN";
}

export function qualityVersion(value) {
  return typeof value === "string" && /^[a-f0-9]{40}$/.test(value) ? value.slice(0, 8) : null;
}

export function qualityCaseRef(value) {
  if (typeof value !== "string") return null;
  if (/^run:[A-Za-z0-9_.-]{1,140}$/.test(value)) return value;
  if (/^qa:[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}:[A-Za-z][A-Za-z0-9_.-]{0,31}$/i.test(value)) return value;
  return null;
}

export function qualityQuery({ days = 30, release = "", dataset = "runtime_technical", method = "all", offset, limit } = {}) {
  if (!Number.isInteger(days) || days < 1 || days > 90) throw new Error("invalid_quality_period");
  if (!CFO_QUALITY_DATASETS.includes(dataset) || !CFO_QUALITY_METHODS.includes(method)) throw new Error("invalid_quality_filter");
  if (dataset === "runtime_technical" && method !== "all") throw new Error("invalid_quality_method");
  if (release !== "" && !/^[a-f0-9]{40}$/.test(release)) throw new Error("invalid_quality_release");
  const query = new URLSearchParams({ days: String(days), dataset, method });
  if (release) query.set("release", release);
  if (offset !== undefined) {
    if (!Number.isSafeInteger(offset) || offset < 0 || offset > 10000) throw new Error("invalid_quality_offset");
    query.set("offset", String(offset));
  }
  if (limit !== undefined) {
    if (!Number.isInteger(limit) || limit < 1 || limit > 100) throw new Error("invalid_quality_limit");
    query.set("limit", String(limit));
  }
  return query.toString();
}
