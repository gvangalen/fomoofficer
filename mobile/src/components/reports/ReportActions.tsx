import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, Text, View } from 'react-native';
import { apiClient } from '../../services/apiClient';
import { exportReportPdf, type ExportPeriod } from '../../services/reportExport';
import { awaitReportGeneration, validReportDate } from '../../services/reportGeneration';
import { useAnalysisResource } from '../../hooks/useAnalysisResource';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
export function ReportActions({period,date,onDate,onGenerated}:{period:ExportPeriod;date?:string;onDate:(date:string)=>void;onGenerated:()=>void}){
 const {appearance}=useAppPreferences();const colors=preferenceColors(appearance);const [busy,setBusy]=useState(false);const [error,setError]=useState('');const [message,setMessage]=useState('');const lock=useRef(false);const alive=useRef(true);
 useEffect(()=>{alive.current=true;return()=>{alive.current=false;};},[]);
 const fetcher=useCallback(()=>apiClient.get<string[]>(`/api/report/${period}/history`),[period]);
 const history=useAnalysisResource({resourceKey:period,fallbackData:[] as string[],fetcher});
 async function generate(){if(lock.current)return;lock.current=true;setBusy(true);setError('');setMessage('Rapport wordt gegenereerd…');try{
 const result=await apiClient.post<{status_token?:string}>(`/api/report/${period}/generate`,{});
 if(!alive.current)return;if(!result.status_token)throw new Error('Geen geldig taakbewijs ontvangen. Er wordt geen extra taak gestart.');
 const success=await awaitReportGeneration(result.status_token,(token,timeoutMs)=>apiClient.request<{state:string;error_code?:string}>(`/api/report/${period}/generation-status`,{method:'POST',body:{status_token:token},timeoutMs:Math.min(15000,timeoutMs)}),()=>alive.current);
 if(success&&alive.current){setMessage('Nieuw rapport beschikbaar.');await history.refresh();onGenerated();}
 }catch(e){if(alive.current){setError(e instanceof Error?e.message:'Genereren mislukt.');setMessage('');}}finally{lock.current=false;if(alive.current)setBusy(false);}}
 async function pdf(){if(lock.current||!validReportDate(date))return;lock.current=true;setBusy(true);setError('');try{await exportReportPdf(period,date);}catch(e){if(alive.current)setError(e instanceof Error?e.message:'PDF export mislukt.');}finally{lock.current=false;if(alive.current)setBusy(false);}}
 const button={minHeight:44,padding:12,borderRadius:12,borderWidth:1,borderColor:colors.border,justifyContent:'center' as const};
 return <View style={{margin:16,gap:12}}><Text style={{color:colors.text,fontWeight:'700'}}>Rapportgeschiedenis</Text>{history.loading?<ActivityIndicator color={colors.accent}/>:null}
 <ScrollView horizontal contentContainerStyle={{gap:8}}>{history.data.filter(validReportDate).map(item=><Pressable accessibilityRole="button" accessibilityState={{selected:item===date}} disabled={busy} key={item} onPress={()=>onDate(item)} style={[button,{backgroundColor:item===date?colors.surfaceMuted:colors.surface}]}><Text style={{color:colors.text}}>{item}</Text></Pressable>)}</ScrollView>
 {!history.loading&&!history.error&&history.data.length===0?<Text style={{color:colors.textMuted}}>Geen eerdere rapporten beschikbaar.</Text>:null}
 {history.error?<Pressable accessibilityRole="button" onPress={()=>history.refresh()} style={button}><Text style={{color:colors.danger}}>Geschiedenis niet beschikbaar. Opnieuw laden</Text></Pressable>:null}
 <View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}><Pressable accessibilityRole="button" disabled={busy} onPress={generate} style={[button,{backgroundColor:colors.accent}]}><Text style={{color:'#fff'}}>{busy?'Even wachten…':'Nieuw rapport genereren'}</Text></Pressable><Pressable accessibilityRole="button" disabled={busy||!validReportDate(date)} onPress={pdf} style={[button,{opacity:!validReportDate(date)?0.4:1}]}><Text style={{color:colors.accent}}>PDF · {date||'geen rapportdatum'}</Text></Pressable></View>
 {message?<Text accessibilityRole="alert" style={{color:colors.textMuted}}>{message}</Text>:null}{error?<Text accessibilityRole="alert" style={{color:colors.danger}}>{error}</Text>:null}</View>;
}
