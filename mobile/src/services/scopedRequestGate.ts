/** Every selection and request gets its own identity, including A → B → A. */
export function createScopedRequestGate() {
  let current: { key: string } | null = null;
  let latest: { selection: { key: string } } | null = null;
  return {
    select(key: string) { current = { key }; return current; },
    activate(selection: { key: string }) { current = selection; latest = null; },
    retire(selection: { key: string }) { if (current === selection) { current = null; latest = null; } },
    isCurrent(selection: { key: string }) { return current === selection; },
    beginRequest(selection: { key: string }) { latest = { selection }; return latest; },
    accepts(ticket: { selection: { key: string } }) { return current === ticket.selection && latest === ticket; },
  };
}

/** Wait for complete current-asset market lists before correcting a requested pair. */
export function selectAnalysisQuote(knownQuotes: string[], requested: string | null | undefined, resolved: boolean) {
  const known = Array.from(new Set(knownQuotes.map(value => value.trim().toUpperCase()).filter(Boolean))).sort();
  const retained = requested?.trim().toUpperCase() || null;
  const quotes = resolved && known.length ? known : retained ? [retained] : [];
  return { quotes, selectedQuote: retained && quotes.includes(retained) ? retained : quotes[0] || null, canPersist: resolved };
}
