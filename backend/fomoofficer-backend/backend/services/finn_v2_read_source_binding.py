"""Server-owned current-request constraints for an existing FINN READ call.

This module chooses no tool and interprets no coaching intent. It keeps an
explicit catalog-valid Main query from being replaced by question/page hints.
The owner adapter remains responsible for query-to-data identity.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import re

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


# These sources do not attest each historical/aggregate row's environment.
# Shared by early subread admission and the owner/run-loaded adapter boundary.
UNPARTITIONED_ENVIRONMENT_READS = frozenset({
    "read_review_history", "read_confirmed_lessons", "read_latest_report",
    "read_saved_setup_inventory", "read_bot_status",
})
MODE_FILTERED_ACCOUNT_READS = frozenset({"read_portfolio", "read_linked_bot"})


@dataclass(frozen=True)
class ReadSourceScope:
    assets: frozenset[str]
    pairs: frozenset[tuple[str, str]]
    environments: frozenset[str]
    excluded_environments: frozenset[str] = frozenset()


@dataclass(frozen=True)
class BoundReadCall:
    call: FinnResponsesToolCall
    reason: str | None = None


def excluded_read_environments(message: str) -> frozenset[str]:
    """Keep the existing explicit account exclusions separate from hints.

    This is a bounded source capability, not a tool/intent selector. Quoted
    examples and negation belonging to another environment grant no exclusion.
    Ambiguous mentions are left to Main rather than turned into an allowlist.
    """
    literal_free = re.sub(r'"[^"\n]*"|“[^”\n]*”|‘[^’\n]*’|\'[^\'\n]*\'', ' ', message)
    selected: set[str] = set()
    excluded: set[str] = set()
    for match in re.finditer(r"\b(?:Paper|Live)\b", literal_free, re.I):
        environment = match.group().lower()
        before = literal_free[max(0, match.start() - 64):match.start()]
        # A negation cannot cross punctuation or a different environment noun.
        before = re.split(r"[.!?,;:\n]|\b(?:Paper|Live)\b", before, flags=re.I)[-1]
        after = literal_free[match.end():match.end() + 48]
        direct_negative = re.search(
            r"\b(?:geen|niet|zonder|no|not|without)\s+(?:(?:mijn|my|de|het|the)\s+)?$",
            before, re.I,
        )
        data_negative = re.search(
            r"\b(?:geen|no|not|without)\s+(?:gegevens|data)\s+(?:uit|van|from)\s+(?:(?:mijn|my|de|het|the)\s+)?$",
            before, re.I,
        )
        if direct_negative or data_negative or re.search(
            r"^(?:[-\s]+(?:account|portefeuille|portfolio|gegevens|data|positie|bot))?"
            r"\s*(?:niet\b|no\b|not\b|moet\s+buiten\s+beschouwing\s+blijven\b|"
            r"buiten\s+beschouwing\s+laten\b)", after, re.I,
        ):
            excluded.add(environment)
        else:
            selected.add(environment)
    return frozenset(excluded - selected)


def bind_current_read_source(call: FinnResponsesToolCall, scope: ReadSourceScope) -> BoundReadCall:
    """Apply only exact current-request data constraints to a selected READ."""
    exclusions = frozenset(call.excluded_read_environments) | scope.excluded_environments
    inputs = dict(call.inputs)
    mode_scoped = (call.name in _ENVIRONMENT_READS
                   or inputs.get("environment") is not None
                   or "read_portfolio" in call.read_tools)
    if mode_scoped and exclusions:
        environment = inputs.get("environment")
        allowed = {"paper", "live"} - exclusions
        if environment in exclusions or not allowed:
            return BoundReadCall(call, "native_read_environment_mismatch")
        if environment is None and len(allowed) == 1:
            inputs["environment"] = next(iter(allowed))
    asset = inputs.get("asset")
    # A collection or one member of a comparison is a model-selected source,
    # not a claim that every tool call must use the first asset in the question.
    # Null selectors on owner-wide inventory/portfolio reads likewise mean all
    # owner rows; the binder must not silently turn them into asset filters.
    single_subject = call.selection_scope not in {"collection", "collection_member"}
    if single_subject:
        # Main's catalog-valid explicit query is the source selection. A
        # question-derived hint may supply a missing default, never veto or
        # overwrite the selector and thereby interpret the question again.
        if (asset is None and len(scope.assets) == 1
                and (call.name in _SINGLE_SUBJECT_ASSET_READS or bool(
                    call.evaluation_operation_id
                    and {"read_active_asset", "read_active_setup", "read_asset_scores"}.intersection(call.read_tools)))):
            inputs["asset"] = next(iter(scope.assets))
        if (len(scope.pairs) == 1 and inputs.get("quote_currency") is None
                and inputs.get("asset") == next(iter(scope.pairs))[0]):
            inputs["quote_currency"] = next(iter(scope.pairs))[1]
    if (len(scope.environments) == 1 and call.name in _ENVIRONMENT_READS
            and inputs.get("environment") is None):
        inputs["environment"] = next(iter(scope.environments))
    return BoundReadCall(replace(call, inputs=inputs, excluded_read_environments=tuple(sorted(exclusions))))
