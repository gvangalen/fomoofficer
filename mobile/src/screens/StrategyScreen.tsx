import { useState } from 'react';
import { ScreenContainer } from '../components/layout/ScreenContainer';
import { StrategyManager } from '../components/plans/StrategyManager';

// Compatibility route; normal strategy navigation now targets Mijn Plan.
export function StrategyScreen() {
  const [refreshKey, setRefreshKey] = useState(0);
  const [refreshing, setRefreshing] = useState(false);
  return <ScreenContainer contentInsetBottom={150} refreshing={refreshing} onRefresh={() => setRefreshKey(value => value + 1)}>
    <StrategyManager refreshKey={refreshKey} onLoadingChange={setRefreshing}/>
  </ScreenContainer>;
}
