import Svg, { Path } from 'react-native-svg';
/** Same geometry and accent as frontend/components/ui/BrandMark.jsx. */
export function BrandMark({size=36,color='#020617'}:{size?:number;color?:string}) {
 return <Svg width={size} height={size} viewBox="0 0 48 48" fill="none" accessible={false}>
  <Path d="M7 8h30l-4.1 8H16v7h14l-4.1 8H16v9H7V8Z" fill={color}/>
  <Path d="M38 8h8l-4.1 8h-8L38 8Z" fill="#315cf5"/>
 </Svg>;
}
