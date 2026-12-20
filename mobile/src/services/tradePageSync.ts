/** Trade ledgers are append-only. Refresh the head without discarding loaded pages. */
export function mergeTradeHead<T extends { id: number }>(loaded: T[], head: { items: T[]; has_more: boolean; next_offset: number | null }) {
  if (!head.has_more) return head;
  const ids = new Set(head.items.map(item => item.id));
  const items = [...head.items, ...loaded.filter(item => !ids.has(item.id))];
  return { ...head, items, next_offset: items.length };
}
