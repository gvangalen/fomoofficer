import { fetchAuth } from "@/lib/api/auth";

export function fetchPlans() {
  return fetchAuth("/api/plans");
}

// Form state is a local draft. The API issues both identities together.
export function savePlan(setup, strategy) {
  const { setup_id, ...rules } = strategy;
  if (setup_id || setup?.id || setup?.setup_id) {
    throw new Error("Open het bestaande plan om het te wijzigen.");
  }
  return fetchAuth("/api/plans", {
    method: "POST",
    body: JSON.stringify({ setup, strategy: rules }),
  });
}

export function editPlan(setupId, strategyId, revision, setup, strategy) {
  if (!revision || !Number.isSafeInteger(Number(strategyId)) || Number(strategyId) <= 0 ||
      !Number.isSafeInteger(Number(setupId)) || Number(setupId) <= 0) {
    throw new Error("Open je plan opnieuw om de laatste versie te zien.");
  }
  return fetchAuth(`/api/plans/${Number(setupId)}`, {
    method: "PATCH",
    body: JSON.stringify({ strategy_id: Number(strategyId), revision, setup, strategy }),
  });
}

export function deletePlan(setupId, strategyId, revision) {
  if (!revision || !Number.isSafeInteger(Number(setupId)) || Number(setupId) <= 0 ||
      (strategyId != null && (!Number.isSafeInteger(Number(strategyId)) || Number(strategyId) <= 0))) {
    throw new Error("Open Mijn Plan opnieuw.");
  }
  const link = `?revision=${encodeURIComponent(revision)}` +
    (strategyId == null ? "" : `&strategy_id=${Number(strategyId)}`);
  return fetchAuth(`/api/plans/${Number(setupId)}${link}`, { method: "DELETE" });
}

const postCopy = (path, fields) => fetchAuth("/api/plans/copies" + path, {
  method: "POST", body: JSON.stringify(fields),
});

export const planCopies = {
  pending: () => fetchAuth("/api/plans/copies"),
  discard: (ref) => fetchAuth("/api/plans/copies/" + encodeURIComponent(ref), { method: "DELETE" }),
  preview: (fields) => postCopy("/preview", fields),
  save: ({ intent, proof, draft_ref }, separate) => postCopy("", { intent, proof, draft_ref, separate }),
  confirm: (ref, fields) => postCopy("/" + encodeURIComponent(ref) + "/confirm", fields),
};
