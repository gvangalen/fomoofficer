export const MAX_SCREENSHOT_BYTES = 3 * 1024 * 1024;
export function validateScreenshot(bytes: Uint8Array) {
  const signature = [137,80,78,71,13,10,26,10];
  if (bytes.length > MAX_SCREENSHOT_BYTES || bytes.length < 24 || signature.some((n,i)=>bytes[i] !== n)) throw new Error('Kies een PNG-screenshot van maximaal 3 MB.');
  return bytes;
}
export function evidenceId(value: unknown): number {
  if (typeof value !== 'number' || !Number.isSafeInteger(value) || value <= 0) throw new Error('Ongeldig bewijs-ID.');
  return value;
}
export function spotReviewPayload(ids: number[], closure: boolean, sameAccount: boolean, key: string) {
  if (!closure || !sameAccount || ids.length < 2 || ids.length > 500 || new Set(ids).size !== ids.length || !/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(key)) throw new Error('Selecteer 2–500 uitvoeringen en bevestig sluiting en hetzelfde account.');
  return { fill_ids: ids.map(evidenceId), closure_confirmed: true, same_account_confirmed: true, idempotency_key: key };
}
/** An operation identifier; never a token or credential. */
export function reviewOperationKey() {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g,c=>{const r=Math.floor(Math.random()*16);return (c==='x'?r:(r&3)|8).toString(16);});
}
export function pngDataUri(bytes: Uint8Array) {
  validateScreenshot(bytes);let binary='';
  for(let i=0;i<bytes.length;i+=8192) binary += String.fromCharCode(...bytes.subarray(i,i+8192));
  return `data:image/png;base64,${btoa(binary)}`;
}
export type DerivativeEpisode={source_id:number;category:string;symbol:string;position_idx:number;episode_key:string;execution_preview?:unknown[];slices?:unknown[];evidence_page_before?:{before_at?:string;before_id?:number}};
export function derivativeReviewPayload(episode:DerivativeEpisode,confirmed:boolean,key:string){
 evidenceId(episode.source_id);
 if(!confirmed||!['linear','inverse'].includes(episode.category)||!/^[0-9a-f]{64}$/.test(episode.episode_key)||!/^[a-zA-Z0-9]{1,40}$/.test(episode.symbol)||!/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(key)||![0,1,2].includes(episode.position_idx)||!episode.execution_preview?.length||episode.execution_preview.length!==episode.slices?.length)throw new Error('Controleer de volledige gesloten positie en bevestig de sluiting.');
 return {source_id:episode.source_id,category:episode.category,symbol:episode.symbol,position_idx:episode.position_idx,episode_key:episode.episode_key,closure_confirmed:true,idempotency_key:key,...episode.evidence_page_before};
}

export function reflectionReviewIds(value:unknown,depth=0):number[]{
 if(!value||typeof value!=='object'||depth>8)return [];
 const result:number[]=[];
 for(const [key,item] of Object.entries(value)) {
  if(key==='review_id'&&typeof item==='number'&&Number.isSafeInteger(item)&&item>0)result.push(item);
  else if(key==='review_ids'&&Array.isArray(item))result.push(...item.filter(v=>typeof v==='number'&&Number.isSafeInteger(v)&&v>0));
  else if(typeof item==='object')result.push(...reflectionReviewIds(item,depth+1));
 }
 return [...new Set(result)];
}
export function orderedReviewMessages<T extends {id:number}>(rows:T[]):T[]{return [...new Map(rows.map(row=>[row.id,row])).values()].sort((a,b)=>a.id-b.id);}
export function reviewDestinationId(item:{subject_type?:string;subject_id?:string|null;evidence?:{review_id?:number}}){
 if(item.subject_type!=='trade_review')return undefined;
 const id=item.evidence?.review_id??Number(item.subject_id);
 if(!Number.isSafeInteger(id)||id<=0)return undefined;
 if(item.subject_id && Number(item.subject_id)!==id)return undefined;
 return id;
}
