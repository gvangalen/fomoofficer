import { useEffect, useRef, useState } from 'react';
import { Text, View } from 'react-native';
import { apiClient } from '../../services/apiClient';
import { botUpdateErrorMessage } from '../../services/botRiskAcknowledgement';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { SegmentedControl } from '../layout/SegmentedControl';
import { AppButton } from '../buttons/AppButton';

export function BotBacktest({ botId }: { botId: number }) {
  const { appearance } = useAppPreferences(); const colors = preferenceColors(appearance);
  const [scenario,setScenario]=useState('default');
  const [result,setResult]=useState<Record<string,unknown>|null>(null);
  const [error,setError]=useState<string|null>(null);
  const [busy,setBusy]=useState(false);const lock=useRef(false);const active=useRef(true);
  useEffect(()=>{active.current=true;return()=>{active.current=false;};},[]);
  async function run(){if(lock.current)return;lock.current=true;setBusy(true);setError(null);setResult(null);try{const data=await apiClient.request<Record<string,unknown>>(`/api/backtest/bot/${botId}`,{method:'POST',query:{scenario},timeoutMs:60000});if(active.current)setResult(data);}catch(e){if(active.current)setError(botUpdateErrorMessage(e));}finally{lock.current=false;if(active.current)setBusy(false);}}
  const performance=result?.performance && typeof result.performance==='object'?result.performance as Record<string,unknown>:result;
  const summary=result?.summary && typeof result.summary==='object'?result.summary as Record<string,unknown>:null;
  return <View style={{padding:16,borderWidth:1,borderColor:colors.border,borderRadius:16,gap:12}}>
    <Text style={{color:colors.text,fontSize:18,fontWeight:'700'}}>Backtest</Text>
    <Text style={{color:colors.textMuted}}>Simuleer de strategie met beschikbare historische backendgegevens. Dit plaatst geen order; historische resultaten voorspellen geen rendement.</Text>
    <SegmentedControl compact items={[{key:'default',label:'Standaard'},{key:'conservative',label:'Conservatief'},{key:'aggressive',label:'Aggressief'}]} selected={scenario} onChange={value=>{if(!busy){setScenario(value);setResult(null);}}}/>
    <AppButton label={busy?'Backtest uitvoeren…':'Backtest uitvoeren'} disabled={busy} onPress={run}/>
    {performance?['initial_balance','final_balance','profit_eur','return_pct','winrate','total_trades','expectancy'].map(key=>performance[key]!=null?<Text key={key} style={{color:colors.text}}>{({initial_balance:'Startkapitaal EUR',final_balance:'Eindkapitaal EUR',profit_eur:'Resultaat EUR',return_pct:'Rendement %',winrate:'Winstpercentage',total_trades:'Aantal trades',expectancy:'Verwachtingswaarde'} as Record<string,string>)[key]}: {String(performance[key])}</Text>:null):null}
    {typeof summary?.message==='string'?<Text style={{color:colors.textMuted}}>{summary.message}</Text>:null}
    {error?<Text accessibilityRole="alert" style={{color:colors.warning}}>{error==='no_historical_data'?'Geen historische gegevens beschikbaar voor deze bot.':error}</Text>:null}
  </View>;
}
