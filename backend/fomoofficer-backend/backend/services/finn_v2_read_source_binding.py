"""Server-owned current-request constraints for an existing FINN READ call.

This module chooses no tool and interprets no coaching intent. It keeps an
explicitly named instrument or environment from being replaced by model/page
arguments before the owner-scoped read adapter runs.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from backend.services.finn_v2_responses_tool_catalog import FinnResponsesToolCall


_SINGLE_SUBJECT_ASSET_READS = frozenset({
    "get_active_asset_context", "get_active_plan_and_strategy", "get_current_asset_scores",
    "get_market_snapshot", "get_indicator_snapshot", "get_current_technical_snapshot",
    "get_decision_history", "get_saved_setup", "get_linked_strategies",
    "get_personal_asset_outlook", "get_forward_returns",
})
_ENVIRONMENT_READS = frozenset({
    "get_portfolio_and_exposure", "get_saved_bots", "get_profile_portfolio_and_bots",
    "get_active_plan_and_strategy", "get_personal_coaching_context",
})


@dataclass(frozen=True)
class ReadSourceScope:
    assets: frozenset[str]
    pairs: frozenset[tuple[str, str]]
    environments: frozenset[str]


@dataclass(frozen=True)
class BoundReadCall:
    call: FinnResponsesToolCall
    reason: str | None = None


def bind_current_read_source(call: FinnResponsesToolCall, scope: ReadSourceScope) -> BoundReadCall:
    """Apply only exact current-request data constraints to a selected READ."""
    inputs = dict(call.inputs)
    asset = inputs.get("asset")
    # A collection or one member of a comparison is a model-selected source,
    # not a claim that every tool call must use the first asset in the question.
    # Null selectors on owner-wide inventory/portfolio reads likewise mean all
    # owner rows; the binder must not silently turn them into asset filters.
    single_subject = call.selection_scope not in {"collection", "collection_member"}
    if single_subject:
        if scope.assets and isinstance(asset, str) and asset.upper() not in scope.assets:
            return BoundReadCall(call, "native_read_asset_mismatch")
        if (len(scope.pairs) == 1 and isinstance(asset, str)
                and asset.upper() == next(iter(scope.pairs))[0]
                and inputs.get("quote_currency") not in {None, next(iter(scope.pairs))[1]}):
            return BoundReadCall(call, "native_read_pair_mismatch")
        asset_scoped_evaluation = bool(
            call.evaluation_operation_id
            and {"read_active_asset", "read_active_setup", "read_asset_scores"}.intersection(call.read_tools)
        )
        if (len(scope.assets) == 1
                and (call.name in _SINGLE_SUBJECT_ASSET_READS or asset_scoped_evaluation)):
            inputs["asset"] = next(iter(scope.assets))
        if len(scope.pairs) == 1 and inputs.get("asset") == next(iter(scope.pairs))[0]:
            inputs["quote_currency"] = next(iter(scope.pairs))[1]
    if len(scope.environments) == 1 and call.name in _ENVIRONMENT_READS:
        environment = next(iter(scope.environments))
        if inputs.get("environment") not in {None, environment}:
            return BoundReadCall(call, "native_read_environment_mismatch")
        inputs["environment"] = environment
    return BoundReadCall(replace(call, inputs=inputs))
