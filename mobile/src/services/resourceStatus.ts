export type ResourceStatusState = { loading?: boolean; refreshing?: boolean; failed?: boolean; received?: boolean; updatedAt?: string };
export function resourceStatusText(state: ResourceStatusState, language: string) {
  const copy = language === 'nl' ? { loading: 'Gegevens laden…', refreshing: 'Gegevens vernieuwen…', failed: 'Ophalen mislukt. Probeer opnieuw.', stale: 'Vernieuwen mislukt; eerder opgehaalde gegevens.', unknown: 'Nog geen gegevens opgehaald.', read: 'Opgehaald om', received: 'Gegevens opgehaald.' }
    : language === 'de' ? { loading: 'Daten werden geladen…', refreshing: 'Daten werden aktualisiert…', failed: 'Abruf fehlgeschlagen. Erneut versuchen.', stale: 'Aktualisierung fehlgeschlagen; zuvor geladene Daten.', unknown: 'Noch keine Daten geladen.', read: 'Abgerufen um', received: 'Daten geladen.' }
    : { loading: 'Loading data…', refreshing: 'Refreshing data…', failed: 'Unable to retrieve data. Retry.', stale: 'Refresh failed; previously retrieved data.', unknown: 'No data retrieved yet.', read: 'Retrieved at', received: 'Data retrieved.' };
  if (state.failed) return state.received ? copy.stale : copy.failed;
  if (state.loading) return copy.loading;
  if (state.refreshing) return copy.refreshing;
  if (!state.received) return copy.unknown;
  return state.updatedAt ? `${copy.read} ${state.updatedAt}` : copy.received;
}
