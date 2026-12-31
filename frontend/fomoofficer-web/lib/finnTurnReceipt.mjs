import { parseFinnChatText } from "./finnChatText.mjs";

// A ref runs on terminal commit, after polling or SSE has selected the winner.
// No rehydration, persisted callback, DOM capture or message payload in the POST.
export function turnReceipt(run, requested, send) {
  const content = run?.response?.content;
  if (!requested || run?.run_id !== requested || !["completed", "clarification_required"].includes(run.status) ||
      !run.completed_at || typeof content !== "string" || !content.trim()) return undefined;
  let sent = false;
  return (node, id, actual) => {
    if (sent || !node?.isConnected || id !== requested || typeof actual !== "string") return;
    sent = true;
    try {
      const expected = parseFinnChatText(content).map((part) => part.text).join("");
      const equal = content === actual && node.textContent === expected;
      Promise.resolve(send(requested, { surface: "web", completed_at: run.completed_at, equal })).catch(() => {});
    } catch { /* Missing evidence stays unknown, independently of the answer. */ }
  };
}
