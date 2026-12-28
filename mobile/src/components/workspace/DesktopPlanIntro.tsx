import { Feather } from '@expo/vector-icons';
import { Pressable, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import planCopy from './desktopPlanCopy.json';
export function DesktopPlanIntro({onCreate,planName,hasStrategy}:{onCreate:()=>void;planName?:string;hasStrategy:boolean}) {
 const {language,appearance}=useAppPreferences();const colors=preferenceColors(appearance);const copy=planCopy[language as keyof typeof planCopy]||planCopy.nl;
 const compact=useWindowDimensions().width<768;
 const steps=[['layers',copy.setupTerm,copy.setupHelp],['activity',copy.strategyTerm,copy.strategyHelp],['shield',copy.planTerm,copy.planHelp]] as const;
 const advice=planName ? `${planName}: ${hasStrategy ? copy.strategyTerm : copy.missingStrategy}.` : copy.noPlansBody;
 if(compact)return <View><Pressable accessibilityRole="button" onPress={onCreate} style={[styles.button,{marginTop:0,backgroundColor:colors.accent}]}><Feather name="plus" size={17} color="#fff"/><Text style={styles.buttonText}>{copy.newPlan}</Text></Pressable></View>;
 return <>
 <View style={[styles.card,{backgroundColor:colors.surface,borderColor:colors.border}]}>
  <View style={styles.header}><Text style={[styles.eyebrow,{color:colors.accent}]}>{copy.eyebrow}</Text><Text style={[styles.title,{color:colors.text}]}>{copy.heading}</Text><Text style={[styles.body,{color:colors.textDim}]}>{copy.intro}</Text>
  <Pressable accessibilityRole="button" onPress={onCreate} style={[styles.button,{backgroundColor:colors.accent}]}><Feather name="plus" size={17} color="#fff"/><Text style={styles.buttonText}>{copy.newPlan}</Text></Pressable></View>
  {steps.map(([icon,title,description],index)=><View key={title} style={[styles.step,{borderTopColor:colors.borderSubtle}]}><View style={styles.icon}><Feather name={icon} size={17} color={colors.accent}/></View><View style={{flex:1,gap:2}}><Text style={[styles.stepTitle,{color:colors.text}]}>{index+1}  {title}</Text><Text style={[styles.description,{color:colors.textDim}]}>{description}</Text></View></View>)}
 </View>
 <View style={[styles.advice,{borderColor:colors.border,backgroundColor:colors.surface}]}><View style={styles.adviceIcon}><Feather name="zap" size={18} color="#fff"/></View><View style={{flex:1,gap:4}}><Text style={[styles.eyebrow,{color:colors.accent}]}>{copy.finnLabel}</Text><Text style={[styles.body,{color:colors.text}]}>{advice}</Text></View></View>
 </>;
}
export function DesktopPlanHelp({planName,hasStrategy}:{planName?:string;hasStrategy:boolean}) {
 const {language,appearance}=useAppPreferences();const colors=preferenceColors(appearance);const copy=planCopy[language as keyof typeof planCopy]||planCopy.nl;
 const steps=[[copy.setupTerm,copy.setupHelp],[copy.strategyTerm,copy.strategyHelp],[copy.planTerm,copy.planHelp]];
 const advice=planName ? `${planName}: ${hasStrategy ? copy.strategyTerm : copy.missingStrategy}.` : copy.noPlansBody;
 return <View style={{gap:8}}><Text style={[styles.body,{color:colors.textDim}]}>{copy.intro}</Text>{steps.map(([title,description])=><Text key={title} style={{color:colors.textDim,lineHeight:21}}>{title}: {description}</Text>)}<Text style={{color:colors.textDim,lineHeight:21}}>{advice}</Text></View>;
}

const styles=StyleSheet.create({card:{borderWidth:1,borderRadius:28,overflow:'hidden',marginBottom:16},header:{padding:20,gap:8},eyebrow:{fontSize:10,fontWeight:'900',letterSpacing:2.4,textTransform:'uppercase'},title:{fontSize:24,lineHeight:30,fontWeight:'900',letterSpacing:-0.6},body:{fontSize:14,lineHeight:22,fontWeight:'500'},button:{alignSelf:'flex-start',flexDirection:'row',alignItems:'center',gap:8,borderRadius:12,paddingHorizontal:16,paddingVertical:10,minHeight:44,marginTop:8},buttonText:{color:'#fff',fontSize:14,fontWeight:'900'},step:{flexDirection:'row',alignItems:'center',gap:12,paddingHorizontal:20,paddingVertical:16,borderTopWidth:1},icon:{width:36,height:36,borderRadius:12,backgroundColor:'#EFF6FF',alignItems:'center',justifyContent:'center'},stepTitle:{fontSize:12,lineHeight:18,fontWeight:'900'},description:{fontSize:12,lineHeight:18,fontWeight:'500'},advice:{borderWidth:1,borderRadius:24,padding:16,flexDirection:'row',gap:12,marginBottom:16},adviceIcon:{width:40,height:40,borderRadius:16,backgroundColor:'#2563EB',alignItems:'center',justifyContent:'center'}});
