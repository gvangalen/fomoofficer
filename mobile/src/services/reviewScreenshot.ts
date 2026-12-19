import { Platform } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import { apiClient } from './apiClient';
import { MAX_SCREENSHOT_BYTES, evidenceId, pngDataUri, validateScreenshot } from './reviewEvidence';
export async function chooseReviewScreenshot(active:()=>boolean) {
 const result=await DocumentPicker.getDocumentAsync({type:'image/png',multiple:false,copyToCacheDirectory:true});
 if(result.canceled)return null;
 const asset=result.assets[0];let cleanup=()=>{};let nativeFile:{size:number;bytes:()=>Promise<Uint8Array>}|null=null;
 try {
  if(Platform.OS!=='web'){const {File,Paths}=await import('expo-file-system');const file=new File(asset.uri);nativeFile=file;if(file.uri.startsWith(Paths.cache.uri.replace(/\/?$/,'/')))cleanup=()=>{if(file.exists)file.delete();};}
  if(!active())return null;
  if(asset.mimeType && asset.mimeType!=='image/png')throw new Error('Alleen PNG is toegestaan.');
  if(typeof asset.size==='number' && asset.size>MAX_SCREENSHOT_BYTES)throw new Error('Screenshot is groter dan 3 MB.');
  let bytes:Uint8Array;
  if(Platform.OS==='web') {
   if(!asset.file || asset.file.size>MAX_SCREENSHOT_BYTES)throw new Error('Ongeldig PNG-bestand.');
   bytes=new Uint8Array(await asset.file.arrayBuffer());
  } else {
   if(!nativeFile || nativeFile.size>MAX_SCREENSHOT_BYTES)throw new Error('Screenshot is groter dan 3 MB.');
   bytes=await nativeFile.bytes();
  }
  return active()?validateScreenshot(bytes):null;
 } finally {cleanup();}
}
export async function getReviewScreenshot(id:number) {
 const bytes=await apiClient.request<Uint8Array>(`/api/bot/trade-reviews/${evidenceId(id)}/screenshot`,{responseType:'bytes',accept:'image/png',maxResponseBytes:MAX_SCREENSHOT_BYTES});
 return pngDataUri(bytes);
}
export function putReviewScreenshot(id:number,bytes:Uint8Array) {
 return apiClient.request(`/api/bot/trade-reviews/${evidenceId(id)}/screenshot`,{method:'PUT',rawBody:validateScreenshot(bytes),contentType:'image/png'});
}
