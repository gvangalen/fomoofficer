import { StyleSheet, Text, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import copy from './desktopPageCopy.json';
export function DesktopPageHeader({page}:{page:'bots'|'profile'|'report'}) {
 const {language,appearance}=useAppPreferences();const colors=preferenceColors(appearance);
 const content=(copy[language as keyof typeof copy]||copy.nl)[page];
 return <View style={[styles.header,{borderLeftColor:colors.accent}]}>
  <Text style={[styles.label,{color:colors.accent}]}>{content.eyebrow}</Text>
  <Text style={[styles.title,{color:colors.text}]}>{content.title}</Text>
  {content.subtitle?<Text style={[styles.subtitle,{color:colors.textDim}]}>{content.subtitle}</Text>:null}
 </View>;
}
const styles=StyleSheet.create({header:{borderLeftWidth:4,paddingLeft:24,gap:8,marginVertical:16},label:{fontSize:11,fontWeight:'900',letterSpacing:3.3,textTransform:'uppercase'},title:{fontSize:32,lineHeight:36,fontWeight:'900',letterSpacing:-0.8},subtitle:{fontSize:15,lineHeight:24,fontWeight:'500'}});
