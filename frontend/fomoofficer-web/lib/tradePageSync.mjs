// Trade ledgers are append-only. Keep loaded pages when refreshing the head.
export function mergeTradeHead(loaded, head) {
  if (!head.has_more) return head;
  const ids = new Set(head.items.map(item => item.id));
  const items = [...head.items, ...loaded.filter(item => !ids.has(item.id))];
  return { ...head, items, next_offset: items.length };
}
