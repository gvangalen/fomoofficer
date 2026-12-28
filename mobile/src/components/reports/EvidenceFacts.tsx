import {useState} from 'react';
import {Text,View} from 'react-native';
import {preferenceColors,useAppPreferences} from '../../preferences/AppPreferencesProvider';
import {ReviewButton} from './ReviewControls';
const labels:Record<string,string>={entry:'Instap',entry_price:'Instapkoers',entry_price_eur:'Instapkoers EUR',exit_price_eur:'Uitstapkoers EUR',stop_loss:'Stop-loss',targets:'Koersdoelen',symbol:'Asset',qty:'Aantal',quantity:'Aantal',at:'Bronmoment',side:'Koop/verkoop',quote_currency:'Koersvaluta',source:'Bron',source_levels:'Oorspronkelijke koersniveaus',max_loss_quote:'Maximaal verlies in koersvaluta',risk_pct_of_position:'Risico als deel van positie (%)',position_value_quote:'Positiewaarde in koersvaluta',entry_at:'Opening',exit_at:'Sluiting',position_idx:'Positie-index',native_pnl:'Resultaat in afrekenvaluta',settle_currency:'Afrekenvaluta',price:'Koers',fee:'Kosten',evidence_revision:'Bewijsversie',is_active:'Actief',ai_plan:'AI-abonnement',ai_requests_limit_day:'Daglimiet AI-verzoeken'};
export function EvidenceFacts({value,title,depth=0}:{value:unknown;title?:string;depth?:number}){
 const {appearance}=useAppPreferences();const c=preferenceColors(appearance);const [expanded,setExpanded]=useState(false);
 if(value==null)return null;
 if(typeof value!=='object')return <Text selectable style={{color:c.text,lineHeight:21}}>{title?`${title}: `:''}{typeof value==='boolean'?(value?'Ja':'Nee'):String(value)}</Text>;
 const rows=Object.entries(value).filter(([key])=>!/(password|access_token|refresh_token|api_key|secret|confirmation_token)/i.test(key));
 const shown=expanded?rows:rows.slice(0,12);
 return <View style={{gap:8,paddingLeft:depth?8:0}}>{title?<Text style={{color:c.text,fontWeight:'700'}}>{title}</Text>:null}{depth>6?<Text style={{color:c.textMuted}}>Diepere gegevens niet in deze samenvatting weergegeven.</Text>:shown.map(([key,item])=><EvidenceFacts key={key} value={item} title={Array.isArray(value)?`${Number(key)+1}`:labels[key]||key.replace(/_/g,' ')} depth={depth+1}/>)}{rows.length>12?<ReviewButton label={expanded?'Minder gegevens':'Alle gegevens tonen'} onPress={()=>setExpanded(v=>!v)}/>:null}</View>;
}
