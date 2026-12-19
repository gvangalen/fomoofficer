import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, Text, TextInput, View } from 'react-native';
import { useAuth } from '../../auth/AuthProvider';
import { apiClient } from '../../services/apiClient';
import { profileGroups, readTraderProfile, writeTraderProfile, validProfileTimeZone, type TraderProfile } from '../../services/traderProfile';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import copies from './traderProfileCopy.json';
export function TraderProfileEditor(){const {user}=useAuth();return <Editor key={user?.id}/>;}
function Editor(){
 const {appearance,language}=useAppPreferences();const colors=preferenceColors(appearance);const copy=copies[language];
 const [form,setForm]=useState<TraderProfile|null>(null);const [zone,setZone]=useState('');const [loading,setLoading]=useState(true);const [saving,setSaving]=useState(false);const [error,setError]=useState('');const [notice,setNotice]=useState('');const [revision,setRevision]=useState(0);
 const lock=useRef(false);const alive=useRef(true);
 useEffect(()=>{alive.current=true;return()=>{alive.current=false;};},[]);
 // Language changes only change labels, never reload or overwrite the draft.
 useEffect(()=>{let active=true;setLoading(true);setError('');apiClient.get<{preferences:Record<string,unknown>}>('/api/assistant/preferences').then(({preferences})=>{if(!active)return;setForm(readTraderProfile(preferences));setZone(typeof preferences.time_zone==='string'?preferences.time_zone:'Europe/Amsterdam');}).catch(()=>{if(active)setError('load');}).finally(()=>{if(active)setLoading(false);});return()=>{active=false;};},[revision]);
 async function save(){if(!form||lock.current)return;setError('');setNotice('');let patch;try{patch=writeTraderProfile(form);}catch{setError('validation');return;}if(!validProfileTimeZone(zone)){setError('zone');return;}lock.current=true;setSaving(true);try{await apiClient.patch('/api/assistant/preferences',{...patch,time_zone:zone.trim()});if(alive.current)setNotice(copy.profilePage.saveSuccess);}catch{if(alive.current)setError('save');}finally{lock.current=false;if(alive.current)setSaving(false);}}
 const options=copy.options as Record<string,Record<string,string>>;const groups=copy.groups as Record<string,{title:string;subtitle:string;placeholder?:string}>;
 return <View style={{gap:14,padding:16,borderWidth:1,borderColor:colors.border,borderRadius:20,backgroundColor:colors.surface}}>
 <Text style={{fontSize:20,fontWeight:'700',color:colors.text}}>{copy.profilePage.traderSection}</Text><Text style={{color:colors.textMuted}}>{copy.profilePage.description}</Text>
 {loading?<ActivityIndicator color={colors.accent}/>:null}
 {!loading&&form? <>{profileGroups.map(([field,optionKey,groupKey])=><View key={field} style={{gap:8}}><Text style={{fontWeight:'700',color:colors.text}}>{groups[groupKey].title}</Text><Text style={{color:colors.textMuted}}>{groups[groupKey].subtitle}</Text><View style={{flexDirection:'row',flexWrap:'wrap',gap:8}}>{Object.entries(options[optionKey]).map(([value,label])=><Pressable key={value} accessibilityRole="checkbox" accessibilityState={{checked:form[field].includes(value)}} disabled={saving} onPress={()=>{setNotice('');setForm({...form,[field]:form[field].includes(value)?form[field].filter(item=>item!==value):[...form[field],value]});}} style={{minHeight:44,padding:12,borderRadius:12,borderWidth:1,borderColor:form[field].includes(value)?colors.accent:colors.border,backgroundColor:form[field].includes(value)?colors.surfaceMuted:colors.surface}}><Text style={{color:form[field].includes(value)?colors.accent:colors.text}}>{label}</Text></Pressable>)}</View></View>)}
 <Text style={{color:colors.text,fontWeight:'700'}}>{groups.traderContext.title}</Text><Text style={{color:colors.textMuted}}>{groups.traderContext.subtitle}</Text><TextInput accessibilityLabel={groups.traderContext.title} multiline maxLength={1000} editable={!saving} value={form.trader_context} placeholder={groups.traderContext.placeholder} placeholderTextColor={colors.textMuted} onChangeText={value=>setForm({...form,trader_context:value})} style={{color:colors.text,borderColor:colors.border,borderWidth:1,padding:12,borderRadius:12,minHeight:100}}/><Text style={{color:colors.textMuted}}>{form.trader_context.length}/1000</Text>
 <Text style={{color:colors.text,fontWeight:'700'}}>{copy.profilePage.timeZoneLabel}</Text><Text style={{color:colors.textMuted}}>{copy.profilePage.timeZoneDescription}</Text><TextInput accessibilityLabel={copy.profilePage.timeZoneLabel} editable={!saving} autoCapitalize="none" autoCorrect={false} value={zone} onChangeText={setZone} style={{color:colors.text,borderWidth:1,borderColor:colors.border,padding:12,minHeight:44,borderRadius:12}}/>
 <Pressable accessibilityRole="button" disabled={saving} onPress={save} style={{minHeight:44,padding:12,borderRadius:12,backgroundColor:colors.accent}}><Text style={{color:'#fff',textAlign:'center'}}>{saving?copy.profilePage.saving:copy.profilePage.save}</Text></Pressable></>:null}
 {error?<Text accessibilityRole="alert" style={{color:colors.danger}}>{error==='zone'?copy.profilePage.timeZoneInvalid:error==='validation'?copy.profilePage.validationError:error==='load'?copy.profilePage.loadError:copy.profilePage.saveError}</Text>:null}
 {error==='load'?<Pressable accessibilityRole="button" onPress={()=>setRevision(revision+1)} style={{minHeight:44,padding:12}}><Text style={{color:colors.accent}}>{copy.profilePage.edit}</Text></Pressable>:null}
 {notice?<Text accessibilityRole="alert" style={{color:colors.success}}>{notice}</Text>:null}
 </View>;
}
