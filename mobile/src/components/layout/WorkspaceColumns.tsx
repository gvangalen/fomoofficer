import { ReactNode } from 'react';
import { View } from 'react-native';
import { useWorkspaceLayout } from '../../hooks/useWorkspaceLayout';

export function WorkspaceColumns({ leading, children }: { leading: ReactNode; children: ReactNode }) {
  const { columns } = useWorkspaceLayout();
  return <View style={{ flexDirection: columns ? 'row' : 'column', alignItems: 'stretch', gap: columns ? 24 : 12 }}>
    <View testID="workspace-leading" style={{ minWidth: 0, ...(columns ? { width: 300 } : {}) }}>{leading}</View>
    <View testID="workspace-detail" style={{ minWidth: 0, flex: columns ? 1 : undefined, gap: 12 }}>{children}</View>
  </View>;
}
