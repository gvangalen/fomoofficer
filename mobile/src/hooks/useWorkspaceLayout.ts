import { useWindowDimensions } from 'react-native';

/** Use the current window, including iPad multitasking, rather than device identity. */
export function useWorkspaceLayout() {
  const { width } = useWindowDimensions();
  return {
    tablet: width >= 720,
    columns: width >= 1000,
    pageGutter: width >= 720 ? 24 : 12,
    dockInset: Math.max(12, (width - 720) / 2),
  };
}
