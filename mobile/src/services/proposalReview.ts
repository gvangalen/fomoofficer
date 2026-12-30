import type { FinnV2ProposalSummary } from './tradamindApi';

const mobileChatOperations = new Set([
  'save_trader_profile', 'select_asset', 'save_trade_plan',
  'create_setup', 'update_setup', 'delete_setup', 'create_strategy', 'update_strategy', 'delete_strategy',
  'create_bot', 'update_bot', 'delete_bot', 'deactivate_bot', 'activate_paper_bot', 'create_manual_trade_plan', 'copy_plan',
  'watchlist_add', 'watchlist_remove', 'create_indicator_configuration', 'update_indicator_configuration', 'delete_indicator_configuration',
]);
export function mobileChatProposalAllowed(proposal: FinnV2ProposalSummary) {
  if (!mobileChatOperations.has(proposal.operation_type)) return false;
  if (['update_bot', 'activate_paper_bot'].includes(proposal.operation_type) && proposal.before_state?.is_live !== false) return false;
  return true;
}

const requiresOwnedTarget = new Set([
  'delete_setup', 'delete_strategy', 'delete_bot', 'deactivate_bot',
  'activate_paper_bot', 'activate_live_bot', 'portfolio_rebalance',
]);

export function proposalHasConfirmableReview(proposal: FinnV2ProposalSummary): boolean {
  const state = proposal.requested_state || {};
  if (proposal.operation_type === 'portfolio_rebalance') return false;
  if (requiresOwnedTarget.has(proposal.operation_type)) {
    const name = proposal.review_target_name;
    return typeof name === 'string' && name.trim().length > 0;
  }
  if (proposal.operation_type === 'manual_order') {
    return typeof state.asset === 'string'
      && ['buy', 'sell'].includes(String(state.side))
      && ['market', 'limit'].includes(String(state.order_type))
      && (state.quantity != null || state.notional != null)
      && (state.order_type !== 'limit' || state.limit_price != null);
  }
  if (proposal.operation_type === 'copy_plan') {
    const doc = state as unknown as import('./mobilePlanApi').PlanCopyDocument;
    return doc.executable === false && Number.isSafeInteger(doc.source?.plan_id)
      && Boolean(doc.source?.name && doc.setup?.name && doc.destination && doc.strategy?.execution_mode)
      && Array.isArray(doc.source.bots) && Array.isArray(doc.existing) && Array.isArray(doc.missing);
  }
  if (proposal.operation_type === 'create_manual_trade_plan') {
    const positive = (value: unknown) => typeof value === 'string' && Number.isFinite(Number(value)) && Number(value) > 0;
    return state.executable === false
      && typeof state.asset === 'string' && state.asset.length > 0
      && ['EUR', 'USDT', 'USD'].includes(String(state.quote_currency))
      && ['long', 'short'].includes(String(state.direction))
      && state.entry_type === 'limit'
      && positive(state.entry_price) && positive(state.quantity)
      && positive(state.stop_loss) && positive(state.max_loss_quote)
      && positive(state.position_value_quote) && positive(state.risk_per_unit_quote)
      && positive(state.risk_pct_of_position)
      && Array.isArray(state.targets) && state.targets.length > 0
      && state.targets.every(positive)
      && Array.isArray(state.reward_risk_by_target)
      && state.reward_risk_by_target.length === state.targets.length;
  }
  return Object.keys(state).length > 0;
}

/** Revalidate the exact server snapshot immediately before confirmation. */
export function mobileProposalSnapshotConfirmable(current: FinnV2ProposalSummary, reviewed: FinnV2ProposalSummary, now = Date.now()) {
  const expiry = Date.parse(current.expires_at);
  return mobileChatProposalAllowed(current) && proposalHasConfirmableReview(current)
    && ['draft','pending_confirmation'].includes(current.status) && Number.isFinite(expiry) && expiry > now
    && current.proposal_id === reviewed.proposal_id && current.operation_type === reviewed.operation_type
    && Boolean(current.payload_hash) && current.payload_hash === reviewed.payload_hash;
}
