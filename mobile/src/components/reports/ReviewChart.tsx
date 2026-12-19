import { Text, View, useWindowDimensions } from 'react-native';
import Svg,{Line,Circle,Text as SvgText} from 'react-native-svg';
import { preferenceColors,useAppPreferences } from '../../preferences/AppPreferencesProvider';
type Candle={at:string;end:string;open:number;close:number;low:number;high:number};
type Marker={at:string;price_eur:number;side:string};
export type ReviewChartData={candles?:Candle[];markers?:Marker[];source?:string;provider_symbol?:string;timeframe?:string};
export function ReviewChart({chart}:{chart:ReviewChartData}){
 const {appearance}=useAppPreferences();const c=preferenceColors(appearance);const {width}=useWindowDimensions();
 const candles=(chart.candles||[]).filter(v=>Number.isFinite(Date.parse(v.at))&&[v.open,v.close,v.low,v.high].every(n=>Number.isFinite(Number(n))&&Number(n)>0));
 if(candles.length<2)return <Text style={{color:c.textMuted}}>Geen volledige koersgrafiek beschikbaar.</Text>;
 const markers=(chart.markers||[]).filter(v=>Number.isFinite(Date.parse(v.at))&&Number(v.price_eur)>0);
 const low=Math.min(...candles.map(v=>Number(v.low)),...markers.map(v=>Number(v.price_eur)));
 const high=Math.max(...candles.map(v=>Number(v.high)),...markers.map(v=>Number(v.price_eur)));
 const first=Date.parse(candles[0].at),last=Date.parse(candles[candles.length-1].end||candles[candles.length-1].at);
 const w=Math.max(200,width-76),x=(at:string)=>45+(Date.parse(at)-first)/Math.max(1,last-first)*(w-55),y=(p:number)=>170-(Number(p)-low)/Math.max(high-low,0.000001)*145;
 return <View style={{gap:8}}><Text style={{color:c.text,fontWeight:'700'}}>Koers en uitvoeringen · EUR</Text><Svg width={w} height={200} accessibilityLabel="Koersgrafiek van deze trade">{[low,(low+high)/2,high].map(v=><SvgText key={v} x={0} y={y(v)} fontSize={9} fill={c.textMuted}>{v.toFixed(2)}</SvgText>)}{candles.map((v,i)=><Line key={i} x1={x(v.at)} x2={x(v.at)} y1={y(v.low)} y2={y(v.high)} stroke={Number(v.close)>=Number(v.open)?c.success:c.danger} strokeWidth={2}/>)}{markers.map((v,i)=><Circle key={`m${i}`} cx={x(v.at)} cy={y(v.price_eur)} r={4} fill={v.side==='buy'?c.accent:c.danger}/>)}</Svg><Text style={{color:c.textMuted,fontSize:12}}>{chart.source||'Bron onbekend'} · {chart.provider_symbol} · {chart.timeframe}</Text><Text style={{color:c.textMuted,fontSize:12}}>{candles[0].at} – {candles[candles.length-1].end}</Text></View>;
}
