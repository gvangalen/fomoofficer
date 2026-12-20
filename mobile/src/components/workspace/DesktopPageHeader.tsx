import { useState } from 'react';
import { Feather } from '@expo/vector-icons';
import desktopWorkspaceCopy from './desktopWorkspaceCopy.json';
import { Pressable, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import copy from './desktopPageCopy.json';
export function DesktopPageHeader({page,title}:{page:'bots'|'profile'|'report';title?:string}) {
 const {language,appearance}=useAppPreferences();const colors=preferenceColors(appearance);
 const compact=useWindowDimensions().width<768;const [showHelp,setShowHelp]=useState(false);
 const helpCopy=desktopWorkspaceCopy[language as keyof typeof desktopWorkspaceCopy]||desktopWorkspaceCopy.nl;
 const steps=page==='bots'?helpCopy.steps.automation:page==='report'?helpCopy.steps.reflection:[];
 const base=(copy[language as keyof typeof copy]||copy.nl)[page];const content={...base,title:title??base.title};
 if(compact)return <View style={{gap:8}}><View style={{flexDirection:'row',alignItems:'center',gap:12}}><Text accessibilityRole="header" style={{flex:1,minWidth:0,color:colors.text,fontSize:24,lineHeight:32,fontWeight:'700'}}>{content.title}</Text><Pressable accessibilityRole="button" accessibilityLabel={language==='nl'?`Uitleg over ${content.title}`:language==='de'?`Informationen: ${content.title}`:`About ${content.title}`} accessibilityState={{expanded:showHelp}} onPress={()=>setShowHelp(v=>!v)} style={{width:44,height:44,alignItems:'center',justifyContent:'center'}}><Feather accessible={false} name="info" size={20} color={colors.accent}/></Pressable></View>{showHelp?<View style={{gap:8}}><Text style={{color:colors.textDim,lineHeight:21}}>{content.subtitle}</Text>{steps.map(step=><Text key={step.label} style={{color:colors.textDim,lineHeight:21}}>{step.label}: {step.description}</Text>)}</View>:null}</View>;
 return <View style={[styles.header,{borderLeftColor:colors.accent}]}>
  <Text style={[styles.label,{color:colors.accent}]}>{content.eyebrow}</Text>
  <Text style={[styles.title,{color:colors.text}]}>{content.title}</Text>
  {content.subtitle?<Text style={[styles.subtitle,{color:colors.textDim}]}>{content.subtitle}</Text>:null}
 </View>;
}
const styles=StyleSheet.create({header:{borderLeftWidth:4,paddingLeft:24,gap:8,marginVertical:16},label:{fontSize:11,fontWeight:'900',letterSpacing:3.3,textTransform:'uppercase'},title:{fontSize:32,lineHeight:36,fontWeight:'900',letterSpacing:-0.8},subtitle:{fontSize:15,lineHeight:24,fontWeight:'500'}});
