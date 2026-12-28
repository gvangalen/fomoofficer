import {apiClient,type ApiRequestOptions} from './apiClient';
import {authApi} from './authApi';
export function isAdminRole(role:unknown){return role==='admin';}
export function adminUserPatch(plan:string,limit:string,active:boolean){
 if(!['free','basis','pro','premium'].includes(plan)||!/^\d+$/.test(limit)||!Number.isSafeInteger(Number(limit))||Number(limit)>1000000)throw new Error('Controleer abonnement en gehele daglimiet.');
 return {ai_plan:plan,ai_requests_limit_day:Number(limit),is_active:active};
}
export async function adminRequest<T>(ownerId:number,active:()=>boolean,path:string,options:ApiRequestOptions={}){
 const me=await authApi.me();
 if(!active()||me.id!==ownerId||!isAdminRole(me.role))throw new Error('Adminsessie is gewijzigd. Open beheer opnieuw.');
 if(!/^\/api\/(admin|system)\//.test(path))throw new Error('Ongeldige beheerroute.');
 return apiClient.request<T>(path,options);
}
