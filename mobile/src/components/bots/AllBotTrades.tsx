import { mergeTradeHead } from '../../services/tradePageSync';
import { useForegroundSync } from '../../hooks/useForegroundSync';
import { useIsFocused } from '@react-navigation/native';
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, Text, View } from 'react-native';
import { useAuth } from '../../auth/AuthProvider';
import { apiClient } from '../../services/apiClient';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import sourceCopy from './desktopBotCopy.json';
type Trade={id:number;executed_at?:string|null;bot_name?:string;symbol?:string;side?:string;qty?:number;amount_eur?:number|null;environment?:string;execution_mode?:string;status?:string};
export function AllBotTrades({refreshKey=0}:{refreshKey?:number}){const {user}=useAuth();return <Trades key={user?.id} ownerId={user?.id??null} refreshKey={refreshKey}/>;}
function Trades({ownerId,refreshKey}:{ownerId:number|null;refreshKey:number}){
 const {appearance,language}=useAppPreferences();const colors=preferenceColors(appearance);const copy=sourceCopy[language as keyof typeof sourceCopy]||sourceCopy.nl;
 const [items,setItems]=useState<Trade[]>([]),[next,setNext]=useState<number|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');const serial=useRef(0);const alive=useRef(true);const lock=useRef(false);
 useEffect(()=>{alive.current=true;return()=>{alive.current=false;serial.current+=1;};},[]);
 const loaded=useRef(items); loaded.current=items;
 const focused=useIsFocused();
 const load=useCallback(async(offset:number,silent=false)=>{if(ownerId===null||lock.current)return;lock.current=true;const ticket=++serial.current;if(!silent)setBusy(true);setError('');try{const result=await apiClient.get<{items:Trade[];has_more:boolean;next_offset:number|null}>('/api/bot/trades/all',{limit:50,offset});if(!alive.current||ticket!==serial.current)return;if(!Array.isArray(result.items))throw new Error('Tradegegevens niet beschikbaar.');const merged=silent?mergeTradeHead(loaded.current,result):result;setItems(current=>offset?[...current,...result.items]:merged.items);setNext(merged.has_more===true&&Number.isSafeInteger(merged.next_offset)&&Number(merged.next_offset)>offset?merged.next_offset:null);}catch(e){if(alive.current&&ticket===serial.current)setError(e instanceof Error?e.message:'Trades laden mislukt.');if(silent)throw e;}finally{lock.current=false;if(alive.current&&ticket===serial.current)setBusy(false);}},[ownerId]);
 useEffect(()=>{void load(0);},[load,refreshKey]);
 useForegroundSync(()=>load(0,true),focused&&ownerId!==null,ownerId);
 const locale=language==='nl'?'nl-NL':language==='de'?'de-DE':'en-US';const value=(v:unknown)=>typeof v==='string'||typeof v==='number'?String(v):'—';const money=(v:unknown)=>typeof v==='number'&&Number.isFinite(v)?new Intl.NumberFormat(locale,{style:'currency',currency:'EUR'}).format(v):'—';
 const row=(values:unknown[],header=false)=><View style={{flexDirection:'row',borderBottomWidth:1,borderColor:header?colors.border:colors.borderSubtle,paddingVertical:14,gap:12}}>{values.map((v,i)=><Text key={i} style={{width:140,fontSize:header?12:14,lineHeight:20,fontWeight:header?'700':'400',color:header?colors.textDim:colors.text}}>{value(v)}</Text>)}</View>;
 const environment=copy.environments as Record<string,string>;const executions=copy.executionModes as Record<string,string>;const statuses=copy.tradeStatuses as Record<string,string>;
 return <View style={{borderRadius:16,borderWidth:1,borderColor:colors.border,padding:20,gap:12}}><Text style={{color:colors.text,fontSize:20,fontWeight:'900'}}>{copy.allTrades}</Text><Text style={{color:colors.textDim,fontSize:14,lineHeight:20}}>{copy.allTradesDescription}</Text>{items.some(t=>t.environment==='unknown')?<Text style={{color:colors.warning,lineHeight:20}}>{copy.legacyEnvironmentHint}</Text>:null}
 {error?<Text accessibilityRole="alert" style={{color:colors.danger}}>{error}</Text>:null}
 <ScrollView horizontal showsHorizontalScrollIndicator><View>{row([copy.date,copy.bot,copy.trade,copy.amount,copy.environment,copy.execution,copy.status],true)}{items.map((trade,index)=><View key={`${trade.id}:${index}`}>{row([trade.executed_at&&Number.isFinite(Date.parse(trade.executed_at))?new Intl.DateTimeFormat(locale,{dateStyle:'medium',timeStyle:'short',timeZone:'Europe/Amsterdam'}).format(new Date(trade.executed_at)):'—',trade.bot_name,`${trade.side==='buy'?copy.buy:trade.side==='sell'?copy.sell:value(trade.side)} ${value(trade.symbol)}`,money(trade.amount_eur),environment[trade.environment||'']||copy.unknown,executions[trade.execution_mode||'']||copy.unknown,statuses[trade.status||'']||copy.unknown])}</View>)}</View></ScrollView>
 {busy?<ActivityIndicator color={colors.accent}/>:!items.length&&!error?<Text style={{color:colors.textDim}}>{copy.noTrades}</Text>:null}
 <View style={{flexDirection:'row',flexWrap:'wrap',gap:12}}>{next!==null?<Pressable accessibilityRole="button" disabled={busy} onPress={()=>void load(next)} style={{minHeight:44,padding:12,borderRadius:8,borderWidth:1,borderColor:colors.border}}><Text style={{color:colors.accent,fontWeight:'700'}}>{copy.loadMore}</Text></Pressable>:null}<Pressable accessibilityRole="button" disabled={busy} onPress={()=>void load(0)} style={{minHeight:44,padding:12}}><Text style={{color:colors.accent,fontWeight:'600'}}>Verversen</Text></Pressable></View>
 </View>;
}
