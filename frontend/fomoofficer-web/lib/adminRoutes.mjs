import { qualityQuery } from "./cfoQualityPresentation.mjs";

// Shared by the provider boundary, administration menu and post-login destination.
export const adminRoutes = {
  today: "/admin",
  qa: "/admin/ai?tab=quality&dataset=qa",
  quality: "/admin/ai?tab=quality",
  selfAssessment: "/admin/cfo-quality/self-assessment",
  ai: "/admin/ai",
  telemetry: "/admin/telemetry",
  users: "/admin/users",
  logs: "/admin/logs",
  support: "/admin/support",
  development: "/admin/ontwikkeling",
  workplaces: "/admin/werkplekken",
};

export function isAdminPath(path) {
  return path === "/admin" || path?.startsWith("/admin/") === true;
}

export function adminDestination(path) {
  if (typeof path !== "string") return null;
  const target = path.replace(/\/$/, "");
  if (Object.values(adminRoutes).includes(target)) return target;
  if (!target.startsWith(adminRoutes.quality + "&")) return null;
  const safe = qualityTarget(new URLSearchParams(target.split("?")[1]));
  return safe === target ? safe : null;
}

export function adminSection(path, tab) {
  if (path === adminRoutes.ai && tab === "quality") return "quality";
  return Object.keys(adminRoutes).find((key) => adminRoutes[key] === path) ?? "today";
}

// Only public filter enums and the reviewed release SHA are bookmarkable.
// Never include user data, case references, search strings or detail payloads.
export function qualityFilters(search) {
  const qa = search.get("dataset") === "qa";
  const fallback = { days: qa ? 90 : 30, release: "", dataset: qa ? "qa" : "runtime_technical", method: "all" };
  const filters = {
    days: Number(search.get("days") || fallback.days),
    dataset: search.get("dataset") || fallback.dataset,
    release: search.get("release") || "",
    method: search.get("method") || "all",
  };
  if (![7, 30, 90].includes(filters.days)) return fallback;
  try {
    qualityQuery(filters);
    return filters;
  } catch {
    return fallback;
  }
}

export function qualityTarget(search) {
  if (!search.has("days") && !search.has("method") && !search.has("release")) {
    return search.get("dataset") === "qa" ? adminRoutes.qa : adminRoutes.quality;
  }
  return adminRoutes.quality + "&" + qualityQuery(qualityFilters(search));
}
