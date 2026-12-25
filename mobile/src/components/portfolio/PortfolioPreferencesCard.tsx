import type { ReactNode } from 'react';
import { useEffect, useRef, useState } from 'react';
import { useIsFocused } from '@react-navigation/native';
import { ActivityIndicator, Pressable, Switch, Text, TextInput, View } from 'react-native';
import { useAuth } from '../../auth/AuthProvider';
import { apiClient } from '../../services/apiClient';
import { allocationKeys, cashPreferenceKey, confirmedAllocationGoal, parseAllocationGoal, validAllocation, type Allocation } from '../../services/portfolioPreferences';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import { translate, type TranslationKey } from '../../i18n';
type GoalCopyKey = Extract<TranslationKey,`portfolio.goal.${string}`> extends `portfolio.goal.${infer Key}` ? Key : never;
type Proposal = { status: string; proposal?: Allocation & { environment: string; explanation?: string; assumptions?: string }; crypto_asset?: string };
/** Mount keyed by account/environment. Profile hosts editor; Portfolio only confirms summaries. */
export function PortfolioPreferencesCard(props: { environment: 'live' | 'paper'; editor?: boolean; flat?: boolean; onSavingChange?: (saving: boolean) => void; onEdit?: () => void; cashPercent?: number | null; allocation?: ReactNode }) {
  const { user } = useAuth();
  return <PreferencesBody key={`${user?.id}:${props.environment}:${Boolean(props.editor)}`} {...props} />;
}
function PreferencesBody({environment, editor=false, onEdit, cashPercent, allocation, flat=false, onSavingChange}: {environment:'live'|'paper';editor?:boolean;flat?:boolean;onSavingChange?:(saving:boolean)=>void;onEdit?:()=>void;cashPercent?:number|null;allocation?:ReactNode}) {
  const { appearance, language }=useAppPreferences(); const colors=preferenceColors(appearance);
  const focused=useIsFocused();
  const cashReadVersion=useRef(0);const hasBlurred=useRef(false);
  const [cashSummaryReady,setCashSummaryReady]=useState(false);
  const [goal,setGoal]=useState(''); const [draft,setDraft]=useState<Allocation|null>(null);
  const [proposal,setProposal]=useState<Proposal|null>(null); const [ready,setReady]=useState(false);
  const [cashEnabled,setCashEnabled]=useState(false);const [cash,setCash]=useState('');
  const [error,setError]=useState<string|null>(null);const [notice,setNotice]=useState('');const [saving,setSaving]=useState(false);
  const [reload,setReload]=useState(0);const lock=useRef(false);const alive=useRef(true);
  useEffect(()=>{alive.current=true;return()=>{alive.current=false;};},[]);
  useEffect(()=>{ let active=true;const cashVersion=++cashReadVersion.current;setCashSummaryReady(false);setReady(false);setError(null);
    apiClient.get<{preferences:Record<string,unknown>}>('/api/assistant/preferences').then(async response=>{
      if(!active||cashVersion!==cashReadVersion.current)return;const prefs=response.preferences; if(!prefs)throw new Error('Voorkeuren niet beschikbaar.');
      const saved=typeof prefs.portfolio_goal==='string'?prefs.portfolio_goal:'';setGoal(saved);setDraft(parseAllocationGoal(saved));
      const pct=prefs[cashPreferenceKey(environment)];if(cashVersion===cashReadVersion.current){setCashEnabled(typeof pct==='number' && pct>0);setCash(typeof pct==='number' && pct>0?String(pct):'');setCashSummaryReady(true);}setReady(true);
      if(!saved){const result=await apiClient.post<Proposal>(`/api/assistant/portfolio-allocation-proposal?locale=${encodeURIComponent(language)}&environment=${environment}`,{});
        if(!active)return;if(result.status==='ready' && result.proposal?.environment!==environment)throw new Error('Voorstel hoort bij een andere portefeuille.');
        setProposal(result);if(result.status==='ready' && result.proposal && validAllocation(result.proposal))setDraft(result.proposal);
      }
    }).catch(e=>{if(active)setError(e.message||'Laden mislukt.');});return()=>{active=false;};
  },[environment,language,reload]);
  useEffect(()=>{
    if(editor)return;
    if(!focused){hasBlurred.current=true;return;}
    if(!hasBlurred.current)return;
    hasBlurred.current=false;
    let active=true;const version=++cashReadVersion.current;setCashSummaryReady(false);
    // Returning refreshes the saved goal and cash status, never a proposal or a write.
    apiClient.get<{preferences:Record<string,unknown>}>('/api/assistant/preferences').then(response=>{
      if(!active||version!==cashReadVersion.current)return;
      if(!response.preferences)throw new Error('Voorkeuren niet beschikbaar.');
      const saved=typeof response.preferences.portfolio_goal==='string'?response.preferences.portfolio_goal:'';
      setGoal(saved);setReady(true);
      if(saved)setDraft(parseAllocationGoal(saved));
      else if(goal){setDraft(null);setProposal({status:'refresh_required'});}
      const pct=response.preferences[cashPreferenceKey(environment)];
      setCashEnabled(typeof pct==='number'&&pct>0);setCash(typeof pct==='number'&&pct>0?String(pct):'');setCashSummaryReady(true);
    }).catch(()=>{if(active&&version===cashReadVersion.current)setCashSummaryReady(false);});
    return()=>{active=false;};
  },[focused,editor,environment,goal]);
  async function save(values:Record<string,unknown>, success:string){if(lock.current||!ready)return false;lock.current=true;setSaving(true);onSavingChange?.(true);setError(null);setNotice('');try{await apiClient.request('/api/assistant/preferences',{method:'PATCH',body:values});if(alive.current)setNotice(success);return true;}catch(e){if(alive.current)setError(e instanceof Error?e.message:'Opslaan mislukt.');throw e;}finally{lock.current=false;onSavingChange?.(false);if(alive.current)setSaving(false);}}
  const confirmedTarget=parseAllocationGoal(goal);
  const button={minHeight:44,padding:12,borderRadius:12,justifyContent:'center' as const};
  const cashStatus=!cashSummaryReady?translate(language,'portfolio.cashAlert.unavailable')
    :cashEnabled?translate(language,'portfolio.cashAlert.active',{percent:new Intl.NumberFormat(language).format(Number(cash))})
      :translate(language,'portfolio.cashAlert.off');
  const copy=(key:GoalCopyKey)=>translate(language,`portfolio.goal.${key}`);
  const percent=(value:number)=>`${new Intl.NumberFormat(language,{maximumFractionDigits:1}).format(value)}%`;
  const summary=confirmedTarget||(!goal&&draft&&validAllocation(draft)?draft:null);
  const knownCash=typeof cashPercent==='number'&&Number.isFinite(cashPercent);
  const confirm=()=>{if(!draft||!validAllocation(draft))return;const value=confirmedAllocationGoal(draft);void save({portfolio_goal:value},'Verdeling bevestigd.').then(saved=>{if(saved&&alive.current)setGoal(value);}).catch(()=>{});};
  if(!editor)return <View style={{gap:16}}>
    {allocation}
    <View style={{gap:16,padding:20,borderWidth:1,borderColor:colors.border,borderRadius:16,backgroundColor:colors.surface}}>
      <View style={{flexDirection:'row',alignItems:'flex-start',gap:12}}>
        <View style={{flex:1,minWidth:0,gap:4}}>
          <Text style={{color:colors.text,fontSize:18,fontWeight:'600'}}>{copy('title')}</Text>
          <Text style={{color:colors.textDim,fontSize:12,lineHeight:18}}>{environment==='live'?'Live':'Paper'} · {goal?copy(confirmedTarget?'confirmed':'saved'):copy('proposal')}</Text>
        </View>
        {onEdit?<Pressable accessibilityRole="button" accessibilityLabel={copy('editLabel')} onPress={onEdit} style={{minHeight:44,justifyContent:'center',paddingHorizontal:4}}><Text style={{color:colors.accent,fontSize:14,fontWeight:'600'}}>{translate(language,'common.edit')}</Text></Pressable>:null}
      </View>
      {!ready&&!error||ready&&!goal&&!proposal&&!error?<ActivityIndicator color={colors.accent}/>:null}
      {!goal&&summary?<Text style={{color:colors.textDim,fontSize:13,lineHeight:20}}>{copy('intro')}</Text>:null}
      {summary?<View style={{flexDirection:'row',gap:12}}>{allocationKeys.map(key=><View key={key} style={{flex:1,minWidth:0,gap:6}}>
        <Text style={{color:colors.textDim,fontSize:12,lineHeight:18,minHeight:36}}>{copy(key==='crypto'&&proposal?.crypto_asset==='BTC'?'bitcoin':key)}</Text>
        <Text style={{color:colors.text,fontSize:24,fontWeight:'600'}}>{percent(summary[key])}</Text>
      </View>)}</View>:goal?<Text style={{color:colors.text,fontSize:14,lineHeight:21}}>{goal}</Text>:null}
      {!goal&&proposal&&proposal.status!=='ready'?<Text style={{color:colors.textDim,fontSize:13,lineHeight:20}}>{copy(proposal.status==='refresh_required'?'refreshProposal':'needsProfile')}</Text>:null}
      {!goal&&proposal?.status==='refresh_required'?<Pressable accessibilityRole="button" onPress={()=>setReload(reload+1)} style={button}><Text style={{color:colors.accent}}>{copy('retry')}</Text></Pressable>:null}
      <View style={{borderTopWidth:1,borderColor:colors.border,paddingTop:16,gap:8}}>
        <View style={{flexDirection:'row',gap:16}}>
          <View style={{flex:1,gap:4}}><Text style={{color:colors.textDim,fontSize:12,lineHeight:18,minHeight:36}}>{copy('cashNow')}</Text><Text style={{color:colors.text,fontSize:20,fontWeight:'600'}}>{knownCash?percent(cashPercent!):'—'}</Text></View>
          {summary?<View style={{flex:1,gap:4}}><Text style={{color:colors.textDim,fontSize:12,lineHeight:18,minHeight:36}}>{copy(confirmedTarget?'cashTarget':'cashProposed')}</Text><Text style={{color:colors.text,fontSize:20,fontWeight:'600'}}>{percent(summary.cash)}</Text></View>:null}
        </View>
        {knownCash&&confirmedTarget?<Text style={{color:colors.textDim,fontSize:12,lineHeight:18}}>{translate(language,'portfolio.goal.difference',{difference:`${cashPercent!-confirmedTarget.cash>=0?'+':''}${new Intl.NumberFormat(language,{maximumFractionDigits:1}).format(cashPercent!-confirmedTarget.cash)}`})}</Text>:null}
      </View>
      {!goal&&summary?<Pressable accessibilityRole="button" disabled={saving} onPress={confirm} style={{...button,alignItems:'center',backgroundColor:colors.accent,opacity:saving?0.5:1}}><Text style={{color:'#fff',fontSize:14,fontWeight:'600'}}>{copy('confirm')}</Text></Pressable>:null}
      <Text style={{color:colors.textDim,fontSize:12,lineHeight:18}}>{cashStatus}</Text>
      {notice?<Text accessibilityRole="alert" style={{color:colors.success}}>{notice}</Text>:null}
      {error?<><Text accessibilityRole="alert" style={{color:colors.danger}}>{error}</Text><Pressable accessibilityRole="button" disabled={saving} onPress={()=>setReload(reload+1)} style={button}><Text style={{color:colors.accent}}>{copy('retry')}</Text></Pressable></>:null}
    </View>
  </View>;
  return <View style={{gap:12,padding:flat?0:20,borderWidth:flat?0:1,borderColor:colors.border,borderRadius:flat?0:16,backgroundColor:colors.surface}}>
    {allocation}
    <Text style={{color:colors.text,fontSize:18,fontWeight:'600'}}>Jouw portefeuilledoel</Text>
    {!ready&&!error?<ActivityIndicator color={colors.accent}/>:null}
    {goal?<Text style={{color:colors.text}}>{goal}</Text>:null}
    <View style={!goal||editor?{gap:12,marginTop:4,borderRadius:12,borderWidth:1,borderColor:colors.border,backgroundColor:colors.surface,padding:16}:{gap:12}}>
    {!goal||editor?<><Text style={{color:colors.text,fontSize:14,fontWeight:'600'}}>{copy(goal?'editAllocation':'proposal')}</Text><Text style={{color:colors.textDim,fontSize:12}}>Voor je {environment==='live'?'Live':'Paper'}-portefeuille</Text></>:null}
    {!goal&&draft?<><Text style={{color:colors.textMuted,fontSize:14,lineHeight:20}}>Op basis van je tradingprofiel en opgeslagen setups stelt CFO deze verdeling voor.</Text><View style={{flexDirection:'row',gap:12}}>{allocationKeys.map(key=><View key={key} style={{flex:1}}><Text style={{color:colors.textDim,fontSize:12,lineHeight:18}}>{key==='stocks'?'Aandelen/ETF’s':key==='crypto'?(proposal?.crypto_asset==='BTC'?'Bitcoin':'Crypto'):'Cash'}</Text>{editor?<TextInput accessibilityLabel={`${key} percentage`} editable={!saving} keyboardType="number-pad" value={Number.isFinite(draft[key])?String(draft[key]):''} onChangeText={value=>setDraft({...draft,[key]:value===''?Number.NaN:Number(value)})} style={{...button,color:colors.text,borderWidth:1,borderColor:colors.border}}/>:<Text style={{color:colors.text,fontSize:24,fontWeight:'600'}}>{draft[key]}%</Text>}</View>)}</View></>:null}
    {editor&&goal&&draft?<View style={{gap:6}}>
      <View style={{flexDirection:'row',gap:12}}>{allocationKeys.map(key=><Text key={key} style={{flex:1,minWidth:0,color:colors.textDim,fontSize:12,lineHeight:18}}>{copy(key)}</Text>)}</View>
      <View style={{flexDirection:'row',gap:12}}>{allocationKeys.map(key=><TextInput key={key} accessibilityLabel={`${key} percentage`} editable={!saving} keyboardType="number-pad" value={Number.isFinite(draft[key])?String(draft[key]):''} onChangeText={value=>setDraft({...draft,[key]:value===''?Number.NaN:Number(value)})} style={{...button,flex:1,minWidth:0,color:colors.text,borderWidth:1,borderColor:colors.border}}/>)}</View>
    </View>:null}
    {editor&&proposal?.proposal?<><Text style={{color:colors.textMuted}}>{proposal.proposal.explanation}</Text><Text style={{color:colors.textMuted}}>{proposal.proposal.assumptions}</Text></>:null}
    {!goal&&proposal&&proposal.status!=='ready'?<Text style={{color:colors.textMuted}}>CFO heeft meer profielinformatie nodig voor een passend voorstel.</Text>:null}
    {draft&&(!goal||editor)?<Pressable accessibilityRole="button" disabled={saving||!validAllocation(draft)} onPress={()=>{if(!validAllocation(draft))return;const value=confirmedAllocationGoal(draft);void save({portfolio_goal:value},'Verdeling bevestigd.').then(saved=>{if(saved&&alive.current)setGoal(value);}).catch(()=>{});}} style={{...button,alignSelf:'flex-start',borderRadius:8,backgroundColor:colors.accent,opacity:saving||!validAllocation(draft)?0.5:1}}><Text style={{color:'#fff',fontSize:14,fontWeight:'600'}}>Verdeling bevestigen</Text></Pressable>:null}
    {!editor&&onEdit?<Pressable accessibilityRole="button" onPress={onEdit} style={button}><Text style={{color:colors.accent,fontSize:14,fontWeight:'600'}}>Aanpassen</Text></Pressable>:null}
    {editor?<Text style={{color:colors.textMuted,fontSize:12}}>Een bevestigd doel geldt voor je beleggingsportefeuille. Dit plaatst geen orders.</Text>:null}
    </View>
    {cashPercent!=null?<Text style={{color:colors.text}}>Huidig cashaandeel: {cashPercent.toFixed(1)}%</Text>:null}
    {cashPercent!=null&&confirmedTarget?<Text style={{color:colors.textMuted}}>Cash wijkt {(cashPercent-confirmedTarget.cash)>=0?'+':''}{(cashPercent-confirmedTarget.cash).toFixed(1)} procentpunt af van je bevestigde doel ({confirmedTarget.cash}%).</Text>:null}
    {editor?<>
    <View style={{flexDirection:'row',alignItems:'center',justifyContent:'space-between'}}><Text style={{color:colors.text,flex:1}}>Cashmelding voor {environment==='live'?'Live':'Paper'}</Text><Switch disabled={!ready||saving} value={cashEnabled} onValueChange={setCashEnabled}/></View>
    <Text style={{color:colors.textMuted}}>CFO waarschuwt wanneer je cashaandeel onder jouw percentage zakt.</Text>
    {cashEnabled?<TextInput accessibilityLabel="Cashmelding onder percentage" editable={!saving} keyboardType="number-pad" placeholder="1–99%" value={cash} onChangeText={setCash} style={{...button,color:colors.text,borderWidth:1,borderColor:colors.border}}/>:null}
    <Pressable accessibilityRole="button" disabled={!ready||saving||(cashEnabled&&(!/^\d+$/.test(cash)||Number(cash)<1||Number(cash)>99))} onPress={()=>{void save({[cashPreferenceKey(environment)]:cashEnabled?Number(cash):0},'Cashmelding opgeslagen.').catch(()=>{});}} style={{...button,backgroundColor:colors.surfaceMuted}}><Text style={{color:colors.accent}}>{saving?'Opslaan…':'Cashmelding opslaan'}</Text></Pressable>
    </>:<View style={{flexDirection:'row',alignItems:'center',gap:12}}>
      <Text style={{color:colors.textDim,fontSize:12,lineHeight:18,flex:1}}>{cashStatus}</Text>
      {onEdit?<Pressable accessibilityRole="button" accessibilityLabel={`${cashStatus}. ${translate(language,'common.edit')}`} onPress={onEdit} style={button}><Text style={{color:colors.accent,fontSize:13}}>{translate(language,'common.edit')}</Text></Pressable>:null}
    </View>}
    {notice?<Text accessibilityRole="alert" style={{color:colors.success}}>{notice}</Text>:null}{error?<><Text accessibilityRole="alert" style={{color:colors.danger}}>{error}</Text><Pressable accessibilityRole="button" disabled={saving} onPress={()=>setReload(reload+1)} style={button}><Text style={{color:colors.accent}}>Opnieuw laden</Text></Pressable></>:null}
  </View>;
}
