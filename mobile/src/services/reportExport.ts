import { Platform } from 'react-native';
import { apiClient } from './apiClient';

export type ExportPeriod = 'daily' | 'weekly' | 'monthly' | 'quarterly';
export function reportPdfPath(period: ExportPeriod, date: string) {
  if (!['daily', 'weekly', 'monthly', 'quarterly'].includes(period) || !/^\d{4}-\d{2}-\d{2}$/.test(date)
    || !Number.isFinite(Date.parse(date)) || new Date(date).toISOString().slice(0, 10) !== date) throw new Error('Ongeldige rapportdatum.');
  return `/api/report/${period}/export/pdf`;
}
export function validatePdf(bytes: Uint8Array) {
  if (bytes.length > 20 * 1024 * 1024 || String.fromCharCode(...bytes.slice(0, 5)) !== '%PDF-') throw new Error('Geen geldig PDF-rapport ontvangen.');
}
export async function exportReportPdf(period: ExportPeriod, date: string) {
  // The protected API client retains normal bearer/cookie authentication and refresh.
  const bytes = await apiClient.bytes(reportPdfPath(period, date), { date });
  validatePdf(bytes);
  const filename = `fomo-officer-${period}-${date}.pdf`;
  if (Platform.OS === 'web') {
    const url = URL.createObjectURL(new Blob([new Uint8Array(bytes).buffer], { type: 'application/pdf' }));
    const link = document.createElement('a'); link.href = url; link.download = filename; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    return;
  }
  const [{ File, Paths }, sharing] = await Promise.all([import('expo-file-system'), import('expo-sharing')]);
  if (!await sharing.isAvailableAsync()) throw new Error('PDF delen is op dit toestel niet beschikbaar.');
  const file = new File(Paths.cache, `${Date.now()}-${Math.random().toString(36).slice(2)}-${filename}`);
  try {
    file.create(); file.write(bytes);
    await sharing.shareAsync(file.uri, { mimeType: 'application/pdf', UTI: 'com.adobe.pdf', dialogTitle: filename });
  } finally { if (file.exists) file.delete(); }
}
