import { Pressable, Text, TextInput, View } from 'react-native';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
export function ReviewButton({label,onPress,disabled=false,danger=false}:{label:string;onPress:()=>void;disabled?:boolean;danger?:boolean}){
 const {appearance}=useAppPreferences();const c=preferenceColors(appearance);
 return <Pressable accessibilityRole="button" disabled={disabled} onPress={onPress} style={{minHeight:44,padding:12,borderWidth:1,borderColor:c.border,borderRadius:12,justifyContent:'center',opacity:disabled?0.45:1}}><Text style={{color:danger?c.danger:c.accent,fontWeight:'600'}}>{label}</Text></Pressable>;
}
export function ReviewInput({label,value,onChangeText,maxLength=1000,disabled=false,multiline=true}:{label:string;value:string;onChangeText:(v:string)=>void;maxLength?:number;disabled?:boolean;multiline?:boolean}){
 const {appearance}=useAppPreferences();const c=preferenceColors(appearance);
 return <View style={{gap:6}}><Text style={{color:c.text}}>{label}</Text><TextInput accessibilityLabel={label} multiline={multiline} value={value} onChangeText={onChangeText} editable={!disabled} maxLength={maxLength} style={{minHeight:multiline?70:48,padding:12,borderRadius:12,borderWidth:1,borderColor:c.border,color:c.text}}/></View>;
}
export function ReviewCheck({label,value,onChange,disabled=false}:{label:string;value:boolean;onChange:(v:boolean)=>void;disabled?:boolean}){
 const {appearance}=useAppPreferences();const c=preferenceColors(appearance);
 return <Pressable accessibilityRole="checkbox" accessibilityState={{checked:value,disabled}} disabled={disabled} onPress={()=>onChange(!value)} style={{minHeight:48,padding:10,flexDirection:'row',gap:10}}><Text style={{color:c.accent}}>{value?'☑':'☐'}</Text><Text style={{color:c.text,flex:1}}>{label}</Text></Pressable>;
}
