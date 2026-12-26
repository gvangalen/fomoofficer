import {useEffect,useRef,useState} from 'react';
import {Pressable,Text,View} from 'react-native';
import {useAuth} from '../../auth/AuthProvider';
import {intelligenceApi,type BrokerAccountMetadata} from '../../services/tradamindApi';
import {preferenceColors,useAppPreferences} from '../../preferences/AppPreferencesProvider';
import copies from '../../services/brokerAccountsCopy.json';
export type BrokerBinding={broker_connection_id:number|null;broker_credential_version:number|null};
export function BrokerAccountPicker({binding,onChange,onValidityChange,locked=false}:{binding:BrokerBinding;onChange:(value:BrokerBinding)=>void;onValidityChange:(valid:boolean)=>void;locked?:boolean}){
 const {user}=useAuth();const owner=user?.id;const {appearance,language}=useAppPreferences();const colors=preferenceColors(appearance);const copy=copies[language as keyof typeof copies]||copies.en;
 const identity=useRef<{owner:unknown}|null>(null);if(identity.current?.owner!==owner)identity.current={owner};const token=identity.current;
 const [snapshot,setSnapshot]=useState<{token:typeof token;accounts:BrokerAccountMetadata[]}|null>(null);
 const validCallback=useRef(onValidityChange);validCallback.current=onValidityChange;
 useEffect(()=>{let retired=false;if(owner)intelligenceApi.brokerAccounts().then(data=>{if(!retired&&identity.current===token)setSnapshot({token,accounts:data.accounts.filter(account=>account.status==='active'&&Number.isSafeInteger(account.broker_credential_version))});}).catch(()=>{if(!retired&&identity.current===token)setSnapshot({token,accounts:[]});});return()=>{retired=true;};},[owner,token]);
 const accounts=snapshot?.token===token?snapshot.accounts:[];
 const valid=accounts.some(account=>account.broker_connection_id===binding.broker_connection_id&&account.broker_credential_version===binding.broker_credential_version);
 useEffect(()=>{validCallback.current(valid);},[valid]);
 return <View style={{gap:8}}><Text style={{color:colors.textDim,fontSize:12}}>{copy.account}{locked?` · ${copy.locked}`:''}</Text>
 {!valid?<Text style={{color:colors.warning}}>{binding.broker_connection_id?copy.unavailable:copy.choose}</Text>:null}
 {accounts.map(account=>{const selected=account.broker_connection_id===binding.broker_connection_id&&account.broker_credential_version===binding.broker_credential_version;return <Pressable key={`${account.broker_connection_id}:${account.broker_credential_version}`} accessibilityRole="radio" accessibilityState={{checked:selected,disabled:locked}} disabled={locked} onPress={()=>onChange({broker_connection_id:account.broker_connection_id,broker_credential_version:account.broker_credential_version})} style={{padding:14,minHeight:48,borderRadius:12,borderWidth:1,borderColor:selected?colors.accent:colors.border}}><Text style={{color:selected?colors.accent:colors.text}}>{account.display_label} · {account.broker_region.toUpperCase()}</Text></Pressable>;})}
 </View>;
}
