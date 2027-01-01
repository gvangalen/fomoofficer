from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, StrictBool, StrictInt, StrictStr, validator

from backend.domain.finn_v2_contract import InformationScope


SCHEMA_VERSION = "2026-08-17.block3"


class TraderProfileData(BaseModel):
    trader_profile: dict[str, List[str]] = Field(default_factory=dict)
    trader_context: Optional[str] = None
    portfolio_goal: Optional[str] = None
    paper_cash_alert_below_pct: Optional[int] = None
    live_cash_alert_below_pct: Optional[int] = None
    has_profile: bool = False


class UserPreferencesData(BaseModel):
    report_style: Optional[str] = None
    tone: Optional[str] = None
    detail_level: Optional[str] = None
    coaching_style: Optional[str] = None
    experience_level: Optional[str] = None
    risk_profile: Optional[str] = None
    selected_asset: Optional[str] = None
    active_asset: Optional[str] = None


class ActiveAssetData(BaseModel):
    symbol: str
    market_id: Optional[int] = None
    pair: Optional[str] = None
    display_name: Optional[str] = None
    asset_class: Optional[str] = None
    provider: Optional[str] = None
    exchange: Optional[str] = None
    market_region: Optional[str] = None
    timezone: Optional[str] = None
    quote_currency: Optional[str] = None
    refresh_policy: Optional[str] = None


class IndicatorConfigurationItem(BaseModel):
    indicator: str
    category: str
    priority: Optional[int] = None
    weight: Optional[float] = None
    enabled: bool = True
    symbol: Optional[str] = None
    asset_class: Optional[str] = None
    source_record_id: Optional[int] = None
    provenance: Optional[str] = None


class IndicatorConfigurationData(BaseModel):
    symbol: str
    market_id: Optional[int] = None
    pair: Optional[str] = None
    asset_class: Optional[str] = None
    owner_user_id: Optional[int] = None
    requested_symbol: Optional[str] = None
    resolved_symbol: Optional[str] = None
    source_record_ids: List[int] = Field(default_factory=list)
    technical: List[IndicatorConfigurationItem] = Field(default_factory=list)
    market: List[IndicatorConfigurationItem] = Field(default_factory=list)
    macro: List[IndicatorConfigurationItem] = Field(default_factory=list)
    scope_by_category: dict[str, str] = Field(default_factory=dict)
    provenance: str = "user_indicator_configs"


class MarketSourceRefData(BaseModel):
    market_id: Optional[int] = None
    measurement_id: int
    source_observed_at_utc: datetime


class AssetScoresData(BaseModel):
    symbol: str
    market_id: Optional[int] = None
    quote_currency: Optional[str] = None
    pair: Optional[str] = None
    market_quote_source_ref: Optional[MarketSourceRefData] = None
    as_of: Optional[date] = None
    source_status: str
    benchmark_score: Optional[float] = None
    benchmark_weights: Optional[Dict[str, float]] = None
    reported_scores: Dict[str, Optional[float]] = Field(default_factory=dict)
    component_source_status: Dict[str, str] = Field(default_factory=dict)
    component_status_explanation: Dict[str, str] = Field(default_factory=dict)
    component_source_observed_at: Dict[str, Dict[str, Optional[str]]] = Field(default_factory=dict)
    source_registration_date_provenance: Dict[str, Any] = Field(default_factory=dict)
    oldest_indicator_source_observed_at: Optional[str] = None
    component_indicator_source_status: Dict[str, Dict[str, str]] = Field(default_factory=dict)
    indicator_evidence: Dict[str, Dict[str, Dict[str, Any]]] = Field(default_factory=dict)


class SetupMarketMatchesData(BaseModel):
    symbol: str
    market_id: Optional[int] = None
    quote_currency: Optional[str] = None
    pair: Optional[str] = None
    as_of: Optional[date] = None
    source_status: str
    benchmark_score: Optional[float] = None
    benchmark_weights: Optional[Dict[str, float]] = None
    reported_scores: Dict[str, Optional[float]] = Field(default_factory=dict)
    component_source_status: Dict[str, str] = Field(default_factory=dict)
    component_status_explanation: Dict[str, str] = Field(default_factory=dict)
    component_source_observed_at: Dict[str, Dict[str, Optional[str]]] = Field(default_factory=dict)
    source_registration_date_provenance: Dict[str, Any] = Field(default_factory=dict)
    component_indicator_source_status: Dict[str, Dict[str, str]] = Field(default_factory=dict)
    oldest_indicator_source_observed_at: Optional[str] = None
    indicator_evidence: Dict[str, Dict[str, Dict[str, Any]]] = Field(default_factory=dict)
    matches: List[Dict[str, Any]] = Field(default_factory=list)


class MarketSnapshotData(BaseModel):
    symbol: str
    market_id: Optional[int] = None
    pair: Optional[str] = None
    source_ref: Optional[MarketSourceRefData] = None
    price: Optional[float] = None
    quote_currency: Optional[str] = None
    price_provider: Optional[str] = None
    change_24h: Optional[float] = None
    volume: Optional[float] = None
    source: str
    as_of: Optional[datetime] = None
    source_observed_at: Optional[datetime] = None
    source_observed_at_utc: Optional[datetime] = None
    source_observed_source_time_raw: Optional[str] = None
    source_observed_zone_verified: Optional[bool] = None


class ForwardReturnYearData(BaseModel):
    year: int
    values: List[Optional[float]] = None


class ForwardReturnPartialData(BaseModel):
    year: int
    index: int
    value: float
    observed_through: date


class ForwardReturnsData(BaseModel):
    symbol: str
    quote_currency_status: Literal["unverified"] = "unverified"
    as_of: Optional[datetime] = None
    history_start: Optional[date] = None
    observed_through: Optional[date] = None
    periods: Dict[str, List[ForwardReturnYearData]] = Field(default_factory=dict)
    partial: Dict[str, ForwardReturnPartialData] = Field(default_factory=dict)


class MacroSnapshotItem(BaseModel):
    indicator: str
    value: Optional[float] = None
    trend: Optional[str] = None
    score: Optional[float] = None
    source_status: Optional[str] = None
    timestamp: Optional[datetime] = None
    source_observed_at: Optional[datetime] = None


class MacroSnapshotData(BaseModel):
    symbol: str
    items: List[MacroSnapshotItem] = Field(default_factory=list)


class TechnicalSnapshotItem(BaseModel):
    indicator: str
    measurement_id: Optional[int] = None
    value: Optional[float] = None
    score: Optional[float] = None
    source_status: Optional[str] = None
    advice: Optional[str] = None
    explanation: Optional[str] = None
    timestamp: Optional[datetime] = None
    source_observed_at: Optional[datetime] = None


class TechnicalSnapshotData(BaseModel):
    symbol: str
    market_id: Optional[int] = None
    pair: Optional[str] = None
    read_at: Optional[datetime] = None
    items: List[TechnicalSnapshotItem] = Field(default_factory=list)


class ActiveSetupData(BaseModel):
    setup_id: int
    name: Optional[str] = None
    symbol: Optional[str] = None
    market_id: Optional[int] = None
    quote_currency: Optional[str] = None
    pair: Optional[str] = None
    pair_identity: Literal["verified", "unknown"] = "unknown"
    timeframe: Optional[str] = None
    setup_type: Optional[str] = None
    setup_style: Optional[str] = None
    description: Optional[str] = None
    saved_market_condition: Dict[str, Any] = Field(default_factory=dict)
    dca_frequency: Optional[str] = None
    dca_trigger_mode: Optional[str] = None
    dca_day: Optional[str] = None
    dca_day_name: Optional[str] = None
    dca_month_day: Optional[int] = None
    min_investment: Optional[float] = None
    min_benchmark_score: Optional[float] = None
    max_benchmark_score: Optional[float] = None
    min_market_score: Optional[float] = None
    max_market_score: Optional[float] = None
    min_macro_score: Optional[float] = None
    max_macro_score: Optional[float] = None
    min_technical_score: Optional[float] = None
    max_technical_score: Optional[float] = None
    setups: List[Dict[str, object]] = Field(default_factory=list)
    setup_count: Optional[int] = None


class InventoryReadFilters(BaseModel):
    asset: Optional[StrictStr] = None
    quote_currency: Optional[StrictStr] = None
    timeframe: Optional[StrictStr] = None
    setup_ids: Optional[List[StrictInt]] = None

    @validator("setup_ids")
    def valid_selected_ids(cls, value):
        if value is not None and (len(value) > 200 or any(v <= 0 for v in value)
                                   or len(set(value)) != len(value)):
            raise ValueError("invalid_inventory_setup_filter")
        return value  # [] is an applied empty ID filter, not an unfiltered read.

    class Config:
        extra = "forbid"


class InventoryReadCoverage(BaseModel):
    """Executor provenance, never a user selection or financial certificate."""
    version: Literal[1] = 1
    owner_user_id: StrictInt = Field(gt=0)
    run_id: StrictStr = Field(min_length=1, max_length=128)
    read_at: datetime
    filters: InventoryReadFilters
    query_limit: StrictInt = Field(gt=0)
    source_head_count: StrictInt = Field(ge=0)
    heads_complete: StrictBool
    strategies_complete: StrictBool
    bots_complete: StrictBool

    @validator("version", pre=True)
    def exact_version(cls, value):
        if type(value) is not int or value != 1:
            raise ValueError("unsupported_inventory_coverage_version")
        return value

    @validator("read_at")
    def aware_read_clock(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("inventory_query_clock_requires_timezone")
        return value

    @validator("heads_complete")
    def no_truncated_complete_claim(cls, value, values):
        if value and values.get("source_head_count", 0) >= values.get("query_limit", 0):
            raise ValueError("truncated_inventory_cannot_be_complete")
        return value

    class Config:
        extra = "forbid"


class VerifiedPlanCounts(BaseModel):
    """Distinct returned parents. A saved link is not proof of trading readiness."""
    returned: StrictInt = Field(ge=0)
    with_saved_strategy: Optional[StrictInt] = Field(default=None, ge=0)
    without_saved_strategy: Optional[StrictInt] = Field(default=None, ge=0)
    unverified_pair_candidates: StrictInt = Field(ge=0)
    all_matches_known: StrictBool

    class Config:
        extra = "forbid"


class SavedSetupInventoryData(BaseModel):
    """Complete owner-scoped setup list; never an active-setup selection."""
    setups: List[Dict[str, object]] = Field(default_factory=list)
    pair_unverified_setups: List[Dict[str, object]] = Field(default_factory=list)
    pair_match_completeness: Literal[
        "not_applicable", "attested", "unknown_marketless_owner_rows",
        "incomplete_source_coverage", "child_identity_conflict",
        "child_identity_unknown", "parent_identity_conflict"] = "not_applicable"
    setup_count: int
    asset_filter: Optional[str] = None
    quote_currency_filter: Optional[str] = None
    timeframe_filter: Optional[str] = None
    complete: bool = False
    coverage: Optional[InventoryReadCoverage] = None
    verified_plan_counts: Optional[VerifiedPlanCounts] = None
    confirmation_rule_field_available: bool = False


class LinkedStrategyData(BaseModel):
    strategy_id: int
    setup_id: Optional[int] = None
    name: Optional[str] = None
    symbol: Optional[str] = None
    market_id: Optional[int] = None
    quote_currency: Optional[str] = None
    pair: Optional[str] = None
    pair_identity: Literal["verified", "unknown"] = "unknown"
    timeframe: Optional[str] = None
    execution_mode: Optional[str] = None
    risk_profile: Optional[str] = None
    entry: Optional[str] = None
    price_currency: Optional[str] = None
    price_currency_status: str = "unconfirmed"
    entry_type: Optional[str] = None
    entry_signal: Optional[Dict[str, Any]] = None
    stop_loss: Optional[str] = None
    targets: List[str] = Field(default_factory=list)
    base_amount: Optional[float] = None
    currency: Optional[str] = None
    setup_name: Optional[str] = None
    setup_type: Optional[str] = None
    dca_amount_mode: Optional[str] = None
    score_source: Optional[str] = None
    score_weights: Optional[Dict[str, float]] = None
    score_weights_policy: Optional[str] = None
    low_threshold: Optional[float] = None
    high_threshold: Optional[float] = None
    low_score_percent: Optional[float] = None
    mid_score_percent: Optional[float] = None
    high_score_percent: Optional[float] = None
    benchmark_zone_percents: Optional[List[float]] = None
    saved_amount_mode: Optional[Literal["fixed", "curve"]] = None
    saved_amount_curve: Optional[dict] = None
    dca_score_bands: List[Dict[str, Any]] = Field(default_factory=list)
    level_geometry: Optional[Dict[str, Any]] = None


class LinkedStrategyCollectionData(BaseModel):
    """Every saved strategy for one owner-scoped setup; no strategy is selected."""

    setup_id: int
    setup_name: Optional[str] = None
    strategies: List[LinkedStrategyData] = Field(default_factory=list)
    strategy_count: int
    complete: bool = True


class LinkedBotData(BaseModel):
    bot_id: int
    name: Optional[str] = None
    symbol: Optional[str] = None
    market_id: Optional[int] = None
    quote_currency: Optional[str] = None
    pair: Optional[str] = None
    pair_identity: Literal["verified", "unknown"] = "unknown"
    linked_plan_pair_status: Literal["verified", "unknown", "conflict"] = "unknown"
    strategy_id: Optional[int] = None
    strategy_name: Optional[str] = None
    setup_id: Optional[int] = None
    setup_name: Optional[str] = None
    is_active: Optional[bool] = None
    operational_status: Optional[Literal["active", "paused"]] = None
    is_live: Optional[bool] = None
    mode: Optional[str] = None
    risk_profile: Optional[str] = None
    budget_total_eur: Optional[float] = None
    budget_limit_enabled: Optional[bool] = None
    paper_initial_cash_eur: Optional[float] = None


class BotExecutionObservation(BaseModel):
    coverage: Literal["unavailable", "no_verified_fill", "linked_ledger_fill"]
    fill_status: Optional[Literal["filled", "partial"]] = None
    environment: Optional[Literal["paper", "live"]] = None
    side: Optional[Literal["buy", "sell"]] = None
    recorded_at: Optional[datetime] = None
    source: Literal["bot_ledger.execute"] = "bot_ledger.execute"


class BotOnlyPaperPosting(BaseModel):
    source: Literal["bot_ledger.execute"] = "bot_ledger.execute"
    environment: Literal["paper"] = "paper"
    side: Literal["buy", "sell"]
    recorded_at: datetime
    attribution: Literal["bot_market_only_no_decision"] = "bot_market_only_no_decision"


class BotStatusData(BaseModel):
    setup_id: Optional[int] = None
    strategy_id: Optional[int] = None
    market_id: Optional[int] = None
    read_basis: Literal["owner_statement", "adapter_only"] = "adapter_only"
    last_execution: Optional[BotExecutionObservation] = None
    latest_attested_booking: Optional[BotExecutionObservation] = None
    paper_bot_booking: Optional[BotOnlyPaperPosting] = None
    last_run_source_raw: Optional[str] = None
    bot_id: int
    read_at: Optional[datetime] = None
    is_active: Optional[bool] = None
    operational_status: Optional[Literal["active", "paused"]] = None
    is_live: Optional[bool] = None
    last_run: Optional[datetime] = None
    mode: Optional[str] = None
    risk_profile: Optional[str] = None
    cadence: Optional[str] = None
    latest_decision: Optional[dict] = None


class WatchlistEntryData(BaseModel):
    symbol: str
    market_id: Optional[int] = None
    quote_currency: Optional[str] = None
    pair: Optional[str] = None
    present: bool = True


class WatchlistData(BaseModel):
    target_asset: Optional[str] = None
    contains_target_asset: bool = False
    symbols: List[WatchlistEntryData] = Field(default_factory=list)


class PortfolioGlobalData(BaseModel):
    currency: Optional[str] = None
    total_equity: Optional[float] = None
    cash_balance: Optional[float] = None
    invested_value: Optional[float] = None
    current_position_value: Optional[float] = None
    realized_pnl: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    total_budget_limit: Optional[float] = None
    allocations_pct: dict[str, float] = Field(default_factory=dict)


class PortfolioBotData(BaseModel):
    market_id: Optional[StrictInt] = None
    broker_connection_id: Optional[StrictInt] = Field(default=None,gt=0)
    broker_credential_version: Optional[StrictInt] = Field(default=None,gt=0)
    broker_binding_status: Optional[Literal["bound","required"]] = None
    bot_id: Optional[int] = None
    name: Optional[str] = None
    symbol: Optional[str] = None
    saved_pair: Optional[str] = None
    saved_pair_identity: Literal["verified", "unknown"] = "unknown"
    linked_plan_pair_status: str = "unknown"
    strategy_id: Optional[int] = None
    strategy_name: Optional[str] = None
    setup_id: Optional[int] = None
    setup_name: Optional[str] = None
    mode: Optional[str] = None
    equity: Optional[float] = None
    cash_eur: Optional[float] = None
    cash_scope: Literal["single_paper_bot_ledger", "live_display_allocation",
                        "unavailable"] = "unavailable"
    position_value_eur: Optional[float] = None
    position_qty: Optional[float] = None
    invested_eur: Optional[float] = None
    realized_pnl_eur: Optional[float] = None
    unrealized_pnl_eur: Optional[float] = None
    result_eur: Optional[float] = None
    portfolio_initialized: bool = False
    valuation_available: bool = False
    valuation_status: str = "unavailable"
    budget_total_eur: Optional[float] = None
    budget_limit_enabled: Optional[bool] = None
    paper_cash_eur: Optional[float] = None
    is_active: Optional[bool] = None
    operational_status: Optional[Literal["active", "paused"]] = None
    is_live: Optional[bool] = None
    price_as_of: Optional[datetime] = None
    price_quote_currency: Optional[str] = None
    source_price_as_of: Optional[datetime] = None
    fx_as_of: Optional[datetime] = None
    fx_eur_per_unit: Optional[float] = None


class PortfolioBrokerHoldingData(BaseModel):
    asset: str
    quantity: float
    value_eur: Optional[float] = None


class HistoricalPaperPortfolioSnapshotData(BaseModel):
    captured_at: datetime
    source_min_at: Optional[datetime] = None
    equity_eur: float
    cash_eur: float
    position_value_eur: float
    covered_bot_count: int
    position_coverage_complete: bool = False
    positions: List[Dict[str, Any]] = Field(default_factory=list)


class PortfolioBrokerAccountData(BaseModel):
    available_cash_eur: Optional[float] = Field(default=None,ge=0,allow_inf_nan=False)
    reserved_cash_eur: Optional[float] = Field(default=None,ge=0,allow_inf_nan=False)
    unallocated_cash_eur: Optional[float] = Field(default=None,ge=0,allow_inf_nan=False)
    broker_connection_id: StrictInt = Field(gt=0)
    broker_credential_version: Optional[StrictInt] = Field(default=None,gt=0)
    broker_name: str
    broker_region: str
    broker_account_scope: Literal["spot"]
    display_label: str
    environment: Literal["live"] = "live"
    currency: Literal["EUR"] = "EUR"
    status: Literal["complete","incomplete"]
    equity_eur: Optional[float] = Field(default=None,ge=0,allow_inf_nan=False)
    cash_eur: Optional[float] = Field(default=None,ge=0,allow_inf_nan=False)
    position_value_eur: Optional[float] = Field(default=None,ge=0,allow_inf_nan=False)
    holdings: List[PortfolioBrokerHoldingData] = Field(default_factory=list)
    as_of: Optional[datetime] = None

    @validator("as_of")
    def require_known_time_zone(cls,value):
        if value is not None and value.tzinfo is None:
            raise ValueError("broker_source_time_zone_unavailable")
        return value


class PairUnverifiedPaperBaseFact(BaseModel):
    """Owner Paper ledger fact; never an attested bot trading pair or account total."""
    bot_id: StrictInt = Field(gt=0)
    base_asset: StrictStr = Field(min_length=1)
    pair_identity: Literal["unknown"] = "unknown"
    fact_scope: Literal["single_paper_bot_ledger"] = "single_paper_bot_ledger"
    cash_eur: float = Field(ge=0, allow_inf_nan=False)
    position_qty: float = Field(ge=0, allow_inf_nan=False)


class PortfolioData(BaseModel):
    broker_accounts: List[PortfolioBrokerAccountData] = Field(default_factory=list)
    global_: PortfolioGlobalData = Field(default_factory=PortfolioGlobalData, alias="global")
    bots: List[PortfolioBotData] = Field(default_factory=list)
    pair_unverified_paper_facts: List[PairUnverifiedPaperBaseFact] = Field(default_factory=list)
    broker_holdings: List[PortfolioBrokerHoldingData] = Field(default_factory=list)
    historical_snapshot: Optional[HistoricalPaperPortfolioSnapshotData] = None
    read_at: Optional[datetime] = None
    valuation_available: bool = False
    environment: Optional[Literal["paper", "live"]] = None
    valuation_status: str = "unavailable"
    pair_match_completeness: str = "not_applicable"
    aggregate_scope: Literal["owner_environment", "owner_all_environments",
                             "asset_filtered", "pair_filtered",
                             "historical_snapshot", "unavailable"] = "unavailable"
    aggregate_basis: Literal["paper_bot_ledgers", "live_broker_accounts",
                             "live_bot_rows", "selected_bot_rows", "historical_snapshot",
                             "unavailable"] = "unavailable"
    available_cash_scope: Literal["owner_broker_accounts", "unavailable"] = "unavailable"
    valuation_as_of: Optional[datetime] = None
    unallocated_cash_eur: Optional[float] = None
    available_cash_eur: Optional[float] = None
    reserved_cash_eur: Optional[float] = None
    exchange_name: Optional[str] = None
    balance_time_basis: Optional[str] = None
    covered_scopes: List[str] = Field(default_factory=list)
    excluded_scopes: List[str] = Field(default_factory=list)

    class Config:
        populate_by_name = True


class LatestReportData(BaseModel):
    report_type: str
    report_date: Optional[date] = None
    symbol: Optional[str] = None
    status: Optional[str] = None
    id: Optional[int] = None
    generated_at: Optional[datetime] = None
    generated_at_amsterdam: Optional[str] = None
    generation_source_time_raw: Optional[str] = None
    generation_time_zone_verified: bool = False
    generation_time_basis: str = "saved_report_generation_without_source_zone"
    market_score: Optional[float] = None
    macro_score: Optional[float] = None
    technical_score: Optional[float] = None
    setup_score: Optional[float] = None
    score_source_snapshot: Optional[Dict[str, Any]] = None
    best_setup: Optional[Dict[str, Any]] = None
    top_setups: List[Dict[str, Any]] = Field(default_factory=list)


class ConfirmedTradeLessonEvidenceData(BaseModel):
    lesson_text: str
    confirmed_at: str
    evidence_revision: Optional[int] = None
    source: str = "user_confirmed_reflection_not_trade_fact_or_original_plan"


class FinnBotOriginEvidenceData(BaseModel):
    run_id: str
    configured_at: datetime
    source: Literal["confirmed_bot_configuration_not_trade_advice"]


class FinnProposalOutcomeEvidenceData(BaseModel):
    proposal_id: str
    run_id: str
    executed_at: datetime
    trading_pair: str
    source: Literal["confirmed_configuration_proposal_and_closed_paper_trade_not_advice_effect"]


class FinnAdviceOutcomeEvidenceData(BaseModel):
    decision_id: str
    source_run_id: str
    choice: Literal["consider", "depart"]
    decided_at: datetime
    trading_pair: str
    source: Literal["explicit_user_choice_exact_paper_order_closed_trade_not_advice_effect"]


class ClosedTradeEvidenceData(BaseModel):
    review_id: int
    symbol: str
    environment: str
    bot_id: Optional[int] = None
    bot_name: Optional[str] = None
    entry_at: datetime
    exit_at: datetime
    pnl_eur: Optional[str] = None
    pnl_basis: str
    has_original_plan: bool
    plan_source_evidence: Optional[Dict[str, Any]] = None
    order_plan_evidence: Optional[Dict[str, Any]] = None
    paper_exit_evidence: Optional[Dict[str, Any]] = None
    paper_exit_decision_at: Optional[datetime] = None
    evidence_ids: List[str] = Field(default_factory=list)
    origin: Optional[str] = None
    analysis_status: Optional[str] = None
    execution_sources: List[str] = Field(default_factory=list)
    themes: List[str] = Field(default_factory=list)
    review_url: Optional[str] = None
    derivative_category: Optional[str] = None
    direction: Optional[str] = None
    position_idx: Optional[int] = None
    settle_currency: Optional[str] = None
    cash_legs_by_currency: List[Dict[str, Any]] = Field(default_factory=list)
    cash_legs_by_currency_count: int = 0
    cash_legs_by_currency_truncated: bool = False
    confirmed_lesson: Optional[ConfirmedTradeLessonEvidenceData] = None
    finn_bot_origin: Optional[FinnBotOriginEvidenceData] = None
    finn_proposal_outcome: Optional[FinnProposalOutcomeEvidenceData] = None
    finn_advice_outcome: Optional[FinnAdviceOutcomeEvidenceData] = None


class ReviewHistoryData(BaseModel):
    items: List[str] = Field(default_factory=list)
    typed_items_complete: bool = False
    recent_bot_decisions: List[Dict[str, Any]] = Field(default_factory=list)
    recent_bot_decision_limit: Optional[int] = None
    recent_bot_decisions_have_more: bool = False
    paper_fills: List[Dict[str, Any]] = Field(default_factory=list)
    latest_bot_decisions: List[Dict[str, Any]] = Field(default_factory=list)
    referenced_bot_decisions: List[Dict[str, Any]] = Field(default_factory=list)
    selected_feed_decision: Optional[Dict[str, Any]] = None
    closed_trade_status: str = "no_data"
    closed_trade_coverage: Dict[str, int] = Field(default_factory=dict)
    closed_trade_review_ids: List[int] = Field(default_factory=list)
    closed_trades: List[ClosedTradeEvidenceData] = Field(default_factory=list)
    weekly_reflection: Optional[Dict[str, Any]] = None
    history_window_days: Optional[int] = None
    closed_trade_window_days: Optional[int] = None
    closed_trade_limit: Optional[int] = None
    requested_review_id: Optional[int] = None
    invalid_requested_week: bool = False
    requested_week_start: Optional[date] = None


class ConfirmedLessonsData(BaseModel):
    selection: str = "latest_active_confirmed_lessons_all_time"
    lessons: List[Dict[str, Any]] = Field(default_factory=list)
    sample_count: int = 0
    has_more: bool = False


ToolDataUnion = Union[
    TraderProfileData,
    UserPreferencesData,
    ActiveAssetData,
    IndicatorConfigurationData,
    AssetScoresData,
    SetupMarketMatchesData,
    MarketSnapshotData,
    ForwardReturnsData,
    MacroSnapshotData,
    TechnicalSnapshotData,
    ActiveSetupData,
    SavedSetupInventoryData,
    LinkedStrategyData,
    LinkedStrategyCollectionData,
    LinkedBotData,
    BotStatusData,
    WatchlistData,
    PortfolioData,
    LatestReportData,
    ReviewHistoryData,
    ConfirmedLessonsData,
]

TOOL_DATA_MODEL_BY_NAME = {
    "TraderProfileData": TraderProfileData,
    "UserPreferencesData": UserPreferencesData,
    "ActiveAssetData": ActiveAssetData,
    "IndicatorConfigurationData": IndicatorConfigurationData,
    "AssetScoresData": AssetScoresData,
    "SetupMarketMatchesData": SetupMarketMatchesData,
    "MarketSnapshotData": MarketSnapshotData,
    "ForwardReturnsData": ForwardReturnsData,
    "MacroSnapshotData": MacroSnapshotData,
    "TechnicalSnapshotData": TechnicalSnapshotData,
    "ActiveSetupData": ActiveSetupData,
    "SavedSetupInventoryData": SavedSetupInventoryData,
    "LinkedStrategyData": LinkedStrategyData,
    "LinkedStrategyCollectionData": LinkedStrategyCollectionData,
    "LinkedBotData": LinkedBotData,
    "BotStatusData": BotStatusData,
    "WatchlistData": WatchlistData,
    "PortfolioData": PortfolioData,
    "LatestReportData": LatestReportData,
    "ReviewHistoryData": ReviewHistoryData,
    "ConfirmedLessonsData": ConfirmedLessonsData,
}

PAYLOAD_TYPE_TO_SCHEMA_NAME = {
    "profile": "TraderProfileData",
    "preferences": "UserPreferencesData",
    "active_asset": "ActiveAssetData",
    "indicator_configuration": "IndicatorConfigurationData",
    "asset_scores": "AssetScoresData",
    "setup_market_matches": "SetupMarketMatchesData",
    "market_snapshot": "MarketSnapshotData",
    "forward_returns": "ForwardReturnsData",
    "macro_snapshot": "MacroSnapshotData",
    "technical_snapshot": "TechnicalSnapshotData",
    "active_setup": "ActiveSetupData",
    "saved_setup_inventory": "SavedSetupInventoryData",
    "linked_strategy": "LinkedStrategyData",
    "linked_bot": "LinkedBotData",
    "bot_status": "BotStatusData",
    "watchlist": "WatchlistData",
    "portfolio": "PortfolioData",
    "latest_report": "LatestReportData",
    "review_history": "ReviewHistoryData",
    "confirmed_lessons": "ConfirmedLessonsData",
}


def parse_tool_payload(schema_name: str | None, payload):
    if payload is None or not schema_name:
        return payload
    model = TOOL_DATA_MODEL_BY_NAME.get(schema_name)
    if model is None or isinstance(payload, model):
        return payload
    return model.parse_obj(payload)


class EvidenceArtifact(BaseModel):
    artifact_id: str
    run_id: str
    user_id: int
    tool_call_id: int
    tool_name: str
    information_scope: Optional[InformationScope] = None
    operation_id: Optional[str] = None
    operation_contract_version: Optional[str] = None
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    asset: Optional[str] = None
    source: str
    resolution_source: str
    user_scoped: bool
    source_as_of: Optional[datetime] = None
    freshness: Literal["fresh", "stale", "unknown", "not_applicable"]
    schema_name: str
    schema_version: str
    content_hash: str
    payload: Optional[Any] = None
    availability: Literal["available", "stale", "ambiguous", "unavailable", "not_collected"]
    error_codes: List[str] = Field(default_factory=list)
    created_at: datetime
    redacted_at: Optional[datetime] = None

    @validator("payload", pre=True, always=True)
    def _parse_payload(cls, value, values):
        return parse_tool_payload(values.get("schema_name"), value)

    class Config:
        smart_union = True
