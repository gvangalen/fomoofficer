import {useEffect,useRef,useState} from 'react';
import {Pressable,Text,View} from 'react-native';
import {useAuth} from '../../auth/AuthProvider';
import {intelligenceApi,type PortfolioBrokerAccount,type PortfolioValueHistory} from '../../services/tradamindApi';
import {preferenceColors,useAppPreferences} from '../../preferences/AppPreferencesProvider';
import {BrokerAccountResult} from '../portfolio/BrokerAccountResult';
import copies from '../../services/brokerAccountsCopy.json';
export function BrokerAccountCard({account,focused,ownerId,labels}:{account:PortfolioBrokerAccount;focused:boolean;ownerId:number;labels:{total:string;cash:string;positions:string;asset:string;quantity:string;value:string}}){
 const {user}=useAuth();const {appearance,language}=useAppPreferences();const colors=preferenceColors(appearance);const copy=copies[language as keyof typeof copies]||copies.en;const locale=language==='nl'?'nl-NL':language==='de'?'de-DE':'en-US';
 const id=account.broker_connection_id,version=account.broker_credential_version;
 const identity=useRef<{owner:unknown;id:number;version:number|null;focused:boolean}|null>(null);if(identity.current?.owner!==user?.id||identity.current?.id!==id||identity.current?.version!==version||identity.current?.focused!==focused)identity.current={owner:user?.id,id,version,focused};const token=identity.current;
 const [open,setOpen]=useState(false);const [snapshot,setSnapshot]=useState<{token:typeof token;data:PortfolioValueHistory|null}|null>(null);
 useEffect(()=>{let retired=false;if(open&&focused&&user?.id===ownerId&&version)intelligenceApi.brokerAccountHistory(id,version).then(data=>{if(!retired&&identity.current===token)setSnapshot({token,data});}).catch(()=>{if(!retired&&identity.current===token)setSnapshot({token,data:null});});return()=>{retired=true;};},[open,focused,user?.id,ownerId,id,version,token]);
 if(user?.id!==ownerId)return null;
 const money=(value:unknown)=>typeof value==='number'&&Number.isFinite(value)?new Intl.NumberFormat(locale,{style:'currency',currency:'EUR'}).format(value):'—';
 const points=snapshot?.token===token?snapshot.data?.points||[]:[];
 return <View style={{padding:20,gap:16,borderWidth:1,borderColor:colors.border,borderRadius:18,backgroundColor:colors.surface}}>
 <View style={{flexDirection:'row',justifyContent:'space-between',gap:12,flexWrap:'wrap'}}><Text style={{color:colors.text,fontSize:18,fontWeight:'600'}}>{account.display_label} · {account.broker_region.toUpperCase()}</Text><Text style={{color:account.status==='complete'?colors.success:colors.warning}}>{account.status==='complete'?copy.complete:copy.partial}</Text></View>
 <View style={{flexDirection:'row',flexWrap:'wrap',gap:16}}>{[[labels.total,account.equity_eur],[labels.cash,account.cash_eur],[labels.positions,account.position_value_eur]].map(([label,value])=><View key={String(label)} style={{width:'45%',minWidth:100}}><Text style={{color:colors.textDim,fontSize:12}}>{label}</Text><Text style={{color:colors.text,fontSize:20,fontWeight:'700',marginTop:4}}>{money(value)}</Text></View>)}
 <BrokerAccountResult focused={focused} connectionId={id} credentialVersion={version} style={{width:'45%',minWidth:100}} valueStyle={{fontSize:20,fontWeight:'700',marginTop:4}}/>
 </View>
 {account.holdings.length?<View style={{gap:12}}><View style={{flexDirection:'row'}}>{[labels.asset,labels.quantity,labels.value].map(label=><Text key={label} style={{flex:1,color:colors.textDim,fontSize:12}}>{label}</Text>)}</View>{account.holdings.map(holding=><View key={holding.asset} style={{flexDirection:'row',gap:8}}><Text style={{flex:1,color:colors.text}}>{holding.asset}</Text><Text style={{flex:1,color:colors.text}}>{typeof holding.quantity==='number'?new Intl.NumberFormat(locale,{maximumFractionDigits:8}).format(holding.quantity):'—'}</Text><Text style={{flex:1,color:colors.text,textAlign:'right'}}>{money(holding.value_eur)}</Text></View>)}</View>:null}
 <Pressable accessibilityRole="button" accessibilityState={{expanded:open}} onPress={()=>setOpen(!open)} style={{minHeight:44,justifyContent:'center'}}><Text style={{color:colors.textDim}}>{copy.history} {open?'⌃':'⌄'}</Text></Pressable>
 {open?<View style={{gap:8}}>{points.length?points.slice(-12).map(point=><View key={point.ts} style={{flexDirection:'row',justifyContent:'space-between',gap:8}}><Text style={{color:colors.textDim,flex:1}}>{new Date(point.ts).toLocaleString(locale,{dateStyle:'short',timeStyle:'short'})}</Text><Text style={{color:colors.text}}>{money(point.equity_eur)}</Text></View>):<Text style={{color:colors.textDim}}>{copy.emptyHistory}</Text>}</View>:null}
 </View>;
}
