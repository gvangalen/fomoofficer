import { useEffect, useRef, useState } from 'react';
import { AppState, Pressable, Text, View, type StyleProp, type ViewStyle, type TextStyle } from 'react-native';
import { Feather } from '@expo/vector-icons';
import { useAuth } from '../../auth/AuthProvider';
import { apiClient } from '../../services/apiClient';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { BottomSheet } from '../sheets/BottomSheet';
import { canShowBrokerResult, readBrokerAccountResult } from '../../services/brokerAccountPerformanceModel';
import copies from '../../services/brokerAccountPerformanceCopy.json';

type Performance = {status:string;reason:string|null;sync_required:boolean;coverage_complete:boolean;
 result_eur:number|null;start_at:string|null;end_at:string|null;opening_equity_eur:number|null;closing_equity_eur:number|null;
 deposits_eur:number|null;withdrawals_eur:number|null;fees_by_currency:Record<string,number>;fees_complete:boolean;account_binding:string|null};
const known=(value:unknown):value is number=>typeof value==='number'&&Number.isFinite(value);
export function BrokerAccountResult({focused,style,valueStyle,connectionId,credentialVersion}:{focused:boolean;style:StyleProp<ViewStyle>;valueStyle:StyleProp<TextStyle>;connectionId?:number|null;credentialVersion?:number|null}) {
 const {user}=useAuth();const owner=user?.id;const {appearance,language}=useAppPreferences();const colors=preferenceColors(appearance);
 const copy=copies[language as keyof typeof copies]||copies.en;
 const identity=useRef<{owner:unknown;focused:boolean;connectionId?:number|null;credentialVersion?:number|null}|null>(null);
 if(identity.current?.owner!==owner||identity.current?.focused!==focused||identity.current?.connectionId!==connectionId||identity.current?.credentialVersion!==credentialVersion)identity.current={owner,focused,connectionId,credentialVersion};
 const token=identity.current;
 const [snapshot,setSnapshot]=useState<{token:typeof token;data:Performance|null;error?:boolean}|null>(null);const [details,setDetails]=useState(false);
 useEffect(()=>{
  if(!owner||!focused||!connectionId||!credentialVersion)return;
  let retired=false;let timer:ReturnType<typeof setTimeout>;const controller=new AbortController();
  const selection={connectionId,credentialVersion};
  const current=()=>!retired&&identity.current===token;
  async function poll(){try{
   if(AppState.currentState==='background'||AppState.currentState==='inactive')return;
   const data=await readBrokerAccountResult<Performance>(
    (path,options)=>apiClient.request<Performance>(path,{...options,timeoutMs:45000}),
    current,controller.signal,data=>{if(current())setSnapshot({token,data});},selection);
   if(!current())return;
   setSnapshot({token,data});
  }catch{if(current())setSnapshot({token,data:null,error:true});}finally{if(current())timer=setTimeout(poll,30000);}}
  void poll();return()=>{retired=true;clearTimeout(timer);controller.abort();};
 },[owner,focused,connectionId,credentialVersion,token]);
 const data=snapshot?.token===token?snapshot.data:null;
 const verified=canShowBrokerResult(data);
 const locale=language==='nl'?'nl-NL':language==='de'?'de-DE':'en-US';
 const money=(value:unknown)=>known(value)?new Intl.NumberFormat(locale,{style:'currency',currency:'EUR',maximumFractionDigits:2}).format(value):'—';
 const date=(value:string|null|undefined)=>value?new Date(value).toLocaleString(locale,{dateStyle:'short',timeStyle:'short'}):'—';
 const reason=copy.reasons[data?.reason as keyof typeof copy.reasons];
 const status=snapshot?.token===token&&snapshot.error?copy.reasons.history_unavailable:!data||data.sync_required?copy.syncing:reason||(data.status==='stale'?copy.stale:copy.unknown);
 return <View style={style}>
  <View style={{flexDirection:'row',alignItems:'center',gap:6}}><Text style={{color:colors.textDim,fontSize:12}}>{copy.result}</Text><Pressable accessibilityRole="button" accessibilityLabel={copy.details} onPress={()=>setDetails(true)} hitSlop={12}><Feather name="info" size={15} color={colors.textDim}/></Pressable></View>
  <Text style={[valueStyle,{color:colors.text}]}>{money(verified?data?.result_eur:null)}</Text>
  {!verified?<Text style={{color:colors.textDim,fontSize:11,marginTop:4}}>{status}</Text>:null}
  {verified&&data?.status==='stale'?<Text style={{color:colors.textDim,fontSize:11}}>{copy.through} {date(data?.end_at)}</Text>:null}
  <BottomSheet visible={details} onClose={()=>setDetails(false)} title={copy.title}>
   <View style={{gap:12}}>{[[copy.since,date(data?.start_at)],[copy.through,date(data?.end_at)],
    [copy.opening,money(data?.opening_equity_eur)],[copy.closing,money(data?.closing_equity_eur)],
    [copy.deposits,money(data?.deposits_eur)],[copy.withdrawals,money(data?.withdrawals_eur)],
    ...(data?.fees_complete?(Object.keys(data.fees_by_currency||{}).length?[]:[[copy.fees,money(0)]]):[[copy.fees,'—']]),
    ...Object.entries(data?.fees_by_currency||{}).map(([currency,value])=>[`${copy.fees} ${currency}`,String(value)])].map(([label,value])=><View key={label} style={{flexDirection:'row',justifyContent:'space-between',gap:12}}><Text style={{color:colors.textDim,flex:1}}>{label}</Text><Text style={{color:colors.text,flex:1,textAlign:'right'}}>{value}</Text></View>)}
   {!verified?<Text style={{color:colors.textDim}}>{status}</Text>:null}</View>
  </BottomSheet>
 </View>;
}
