import { Platform } from 'react-native';
import * as ExpoSecureStore from 'expo-secure-store';
function requiredBrowserStorage() {
  if (typeof window === 'undefined' || !window.localStorage) throw new Error('Duurzame orderopslag niet beschikbaar. Handelen is geblokkeerd.');
  return window.localStorage;
}
export async function readOrderRecovery(key: string) {
  return Platform.OS === 'web' ? requiredBrowserStorage().getItem(key) : ExpoSecureStore.getItemAsync(key);
}
export async function saveOrderRecovery(key: string, value: string) {
  if (Platform.OS === 'web') requiredBrowserStorage().setItem(key, value);
  else await ExpoSecureStore.setItemAsync(key, value);
  if (await readOrderRecovery(key) !== value) throw new Error('Orderstatus kon niet duurzaam worden opgeslagen. Geen order verstuurd.');
}
export async function clearOrderRecovery(key: string) {
  if (Platform.OS === 'web') requiredBrowserStorage().removeItem(key);
  else await ExpoSecureStore.deleteItemAsync(key);
}
