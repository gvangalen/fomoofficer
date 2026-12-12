const ACTIVE_STATUSES = new Set(["unread", "read"]);
const HISTORICAL_STATUSES = new Set(["resolved", "handled", "archived"]);

export function isFeedUnread(item) {
  if (!item) return false;
  if (item.read_state === "unread") return true;
  if (item.read_state === "read" || item.read_state === "unknown") return false;
  return item.status === "unread";
}

export function canDiscussFeedItem(item, history) {
  if (!item) return false;
  if (item.event_type?.endsWith("_report_ready") &&
      !["benchmark_unavailable", "benchmark_available"].includes(item.evidence?.attention_kind)) return false;
  if (ACTIVE_STATUSES.has(item.status)) return true;
  if (!history) return false;
  if (item.event_type === "data_blocked") return true;
  // An old bot decision is still a valid read-only discussion when its
  // owner-scoped decision can be reloaded. Expiry closes the notification,
  // not the historical decision or its source link.
  return item.event_type === "bot_decision" && HISTORICAL_STATUSES.has(item.status) &&
    /^[1-9]\d*$/.test(String(item.evidence?.decision_id ?? ""));
}

export function canUpdateFeedStatus(item) {
  return Boolean(item && ACTIVE_STATUSES.has(item.status));
}
