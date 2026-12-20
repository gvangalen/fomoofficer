// Preserve local rich cards and drafts. Never deduplicate turns by text alone.
export function appendConversationSuffix(local, remote) {
  if (remote.length <= local.length) return local;
  if (!local.every((item, index) => item.role === remote[index]?.role && item.text === remote[index]?.text)) return local;
  return [...local, ...remote.slice(local.length)];
}
