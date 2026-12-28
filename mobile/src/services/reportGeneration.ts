export function validReportDate(value: unknown): value is string {
 return typeof value==='string' && /^\d{4}-\d{2}-\d{2}$/.test(value) && Number.isFinite(Date.parse(value)) && new Date(value).toISOString().slice(0,10)===value;
}
export async function awaitReportGeneration(token: string, status: (token:string, timeoutMs:number)=>Promise<{state:string;error_code?:string}>, active:()=>boolean, sleep=(ms:number)=>new Promise<void>(resolve=>setTimeout(resolve,ms)), now=Date.now) {
 const deadline=now()+120000;
 while(active() && now()<deadline){const result=await status(token,Math.max(1,deadline-now()));if(!active())return false;if(result.state==='SUCCESS')return true;if(result.state==='FAILURE'||result.state==='REVOKED')throw new Error(result.error_code==='ai_rate_limited'?'AI-limiet bereikt. Probeer later opnieuw.':'Rapport genereren mislukt.');await sleep(Math.min(1500,Math.max(0,deadline-now())));}
 if(active())throw new Error('Genereren duurt langer dan twee minuten. Ververs later; er is geen nieuwe taak gestart.');return false;
}
