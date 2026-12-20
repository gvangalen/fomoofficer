import { Feather } from '@expo/vector-icons';
import { useRoute } from '@react-navigation/native';
import { useState, type ReactNode } from 'react';
import { Pressable, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
import desktopCopy from './desktopWorkspaceCopy.json';

// Native rendering of FinnWorkspaceShell.jsx's workspace section and WorkspaceSteps.
// Copy is taken from the web dictionaries; content stays in the same page order.
const workflows: Record<string, 'portfolio'|'analysis'|'plan'|'automation'|'reflection'> = {
  Portfolio: 'portfolio', Watchlist: 'analysis', Setup: 'plan', Strategy: 'plan',
  Automation: 'automation', Report: 'reflection',
};
const icons: Record<string, (keyof typeof Feather.glyphMap)[]> = {
  portfolio: ['credit-card','shield','check-square'], analysis: ['search','bar-chart-2','sun'],
  automation: ['clipboard','cpu','shield'], reflection: ['file-text','check-square','trending-up'],
};
export function DesktopWorkspaceFrame({ children, help }: { children: ReactNode; help?: ReactNode }) {
  const { name } = useRoute();
  const compact = useWindowDimensions().width < 768;
  const [showSteps, setShowSteps] = useState(false);
  const { language, appearance } = useAppPreferences();
  const colors = preferenceColors(appearance);
  const copy = desktopCopy[language as keyof typeof desktopCopy] || desktopCopy.nl;
  const workflow = workflows[name];
  const meta = workflow ? copy.pages[workflow] : null;
  const steps = workflow && workflow !== 'plan' ? copy.steps[workflow] : [];
  const stepsLabel = language === 'nl' ? 'Werkwijze' : language === 'de' ? 'Ablauf' : 'Workflow';
  if (compact) return <View style={{ gap: 12 }}>
    {meta && ['Watchlist', 'Setup', 'Strategy'].includes(name) ? <View style={{ gap: 8 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <Text accessibilityRole="header" style={{ flex: 1, minWidth: 0, color: colors.text, fontSize: 24, lineHeight: 32, fontWeight: '700' }}>{name === 'Strategy' ? language === 'nl' ? 'Strategieën' : language === 'de' ? 'Strategien' : 'Strategies' : meta.label}</Text>
        <Pressable accessibilityRole="button" accessibilityLabel={language === 'nl' ? 'Uitleg over deze pagina' : language === 'de' ? 'Informationen zu dieser Seite' : 'About this page'} accessibilityState={{ expanded: showSteps }} onPress={() => setShowSteps(v => !v)} style={{ width: 44, height: 44, alignItems: 'center', justifyContent: 'center' }}><Feather name="info" size={20} color={colors.accent}/></Pressable>
      </View>
      {showSteps ? <View style={{ gap: 8 }}><Text style={{ color: colors.textDim, lineHeight: 21 }}>{meta.description}</Text>{steps.map(step => <Text key={step.label} style={{ color: colors.textDim, lineHeight: 21 }}>{step.label}: {step.description}</Text>)}{help}</View> : null}
    </View> : null}
    {children}
  </View>;
  return <View style={[styles.frame, { backgroundColor: colors.surface, borderColor: colors.border }, compact && styles.compactFrame]}>
    {meta ? <>
      <View style={[styles.header, { borderBottomColor: colors.borderSubtle }, compact && styles.compactHeader]}>
        <View style={styles.eyebrowRow}><Feather name="git-branch" size={12} color={colors.accent}/><Text style={[styles.eyebrow,{color:colors.accent}]}>{meta.eyebrow}</Text></View>
        <Text style={[styles.title,{color:colors.text}]}>{meta.label}</Text>
        <Text style={[styles.description,{color:colors.textDim}]}>{meta.description}</Text>
      </View>
      {compact && steps.length ? <Pressable accessibilityRole="button" accessibilityLabel={stepsLabel} accessibilityState={{expanded:showSteps}} onPress={()=>setShowSteps(value=>!value)} style={styles.stepsToggle}>
        <Text style={{color:colors.accent,fontSize:14,fontWeight:'600'}}>{stepsLabel}</Text>
        <Feather name={showSteps?'chevron-up':'chevron-down'} size={18} color={colors.accent}/>
      </Pressable> : null}
      {steps.length && (!compact || showSteps) ? <View style={[styles.steps,{backgroundColor:colors.surfaceMuted,borderColor:colors.border}]}>{steps.map((step,index)=><View key={step.label} style={styles.step}>
        <Feather name={icons[workflow!]?.[index] || 'layers'} size={19} color={colors.textDim}/>
        <View style={styles.stepCopy}><Text style={[styles.stepTitle,{color:colors.text}]}>{index+1}  {step.label}</Text><Text style={[styles.stepDescription,{color:colors.textDim}]}>{step.description}</Text></View>
      </View>)}</View>:null}
    </>:null}
    <View style={styles.content}>{children}</View>
  </View>;
}
const styles=StyleSheet.create({
  frame:{borderRadius:16,borderWidth:1,padding:16},
  compactFrame:{borderWidth:0,borderRadius:0,padding:0,backgroundColor:'transparent'},
  compactHeader:{paddingHorizontal:4,paddingBottom:8,marginBottom:0},
  stepsToggle:{flexDirection:'row',alignItems:'center',justifyContent:'space-between',minHeight:44,paddingHorizontal:4,marginBottom:8},
  header:{gap:8,borderBottomWidth:1,paddingBottom:16,marginBottom:16},
  eyebrowRow:{flexDirection:'row',alignItems:'center',gap:8},
  eyebrow:{fontSize:10,fontWeight:'900',letterSpacing:2.8,textTransform:'uppercase',flexShrink:1},
  title:{fontSize:24,lineHeight:32,fontWeight:'700',letterSpacing:-0.6},
  description:{fontSize:14,lineHeight:20,fontWeight:'500'},
  status:{flexDirection:'row',alignItems:'center',alignSelf:'flex-start',gap:8,borderWidth:1,borderColor:'#A7F3D0',backgroundColor:'#ECFDF5',borderRadius:999,paddingHorizontal:12,paddingVertical:6},
  dot:{width:8,height:8,borderRadius:4,backgroundColor:'#10B981'},
  statusText:{fontSize:10,fontWeight:'900',letterSpacing:2,color:'#047857',textTransform:'uppercase'},
  steps:{borderWidth:1,borderRadius:12,marginBottom:20,overflow:'hidden'},
  step:{flexDirection:'row',alignItems:'center',gap:12,paddingHorizontal:16,paddingVertical:14},
  stepCopy:{flex:1,gap:2},stepTitle:{fontSize:14,lineHeight:20,fontWeight:'600'},stepDescription:{fontSize:12,lineHeight:20,fontWeight:'500'},
  content:{gap:16},
});
