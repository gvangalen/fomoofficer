/** Append a server suffix only after verifying the entire local transcript prefix.
 * Position matters: identical repeated messages are separate turns. Local rich
 * cards/feedback are retained and a divergent or partial snapshot is ignored.
 */
export function appendConversationSuffix<T extends object>(local: T[], remote: T[]): T[] {
  if (remote.length <= local.length) return local;
  if (!local.every((item, index) => (item as { role?: string }).role === (remote[index] as { role?: string })?.role && (item as { text?: string }).text === (remote[index] as { text?: string })?.text)) return local;
  return [...local, ...remote.slice(local.length)];
}

/** Historical reviews already rendered locally do not block later plain turns. */
export function hasUnseenConversationReview(localCount: number, remote: { content?: string; pending_proposal?: unknown; guided_draft?: unknown }[]) {
  return remote.filter(item => item.content?.trim()).slice(localCount).some(item => Boolean(item.pending_proposal || item.guided_draft));
}
