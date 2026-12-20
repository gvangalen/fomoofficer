import { Text } from 'react-native';
import { resourceStatusText, type ResourceStatusState } from '../../services/resourceStatus';
import { preferenceColors, useAppPreferences } from '../../preferences/AppPreferencesProvider';
/** Retrieval status only. A successful read does not certify source freshness or execution. */
export function ResourceStatus(props: ResourceStatusState) {
  const { appearance, language } = useAppPreferences();
  const colors = preferenceColors(appearance);
  return <Text accessibilityLiveRegion="polite" style={{ color: props.failed ? colors.warning : colors.textDim, fontSize: 12, lineHeight: 18, flexShrink: 1 }}>{resourceStatusText(props, language)}</Text>;
}
